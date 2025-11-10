"""
FastAPI Main Application

This is the main FastAPI application for the Insider Threat Dashboard.
It provides REST API endpoints for user authentication, risk score retrieval,
and admin dashboard functionality.
"""

import logging
from contextlib import asynccontextmanager
from typing import Dict, Any, List, Optional
from fastapi import FastAPI, HTTPException, Depends, Request, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
import uvicorn

from config import get_settings
from utils import setup_logger, create_error_response, create_success_response, get_current_timestamp
from supabase_client import get_supabase_client
from ml_pipeline import initialize_ml_pipeline
from clerk_auth import get_current_user, get_current_admin_user, AuthenticatedUser
from webhook_handler import get_webhook_handler
from monitoring import get_monitor
from alert_service import alert_service, risk_monitor, page_monitor, AlertSeverity
from email_service import get_email_service

# Configure logging
logger = setup_logger(__name__)

# Pydantic models for request/response validation
class HealthResponse(BaseModel):
    """Health check response model"""
    status: str
    message: str
    timestamp: str
    services: Dict[str, bool]

class ErrorResponse(BaseModel):
    """Error response model"""
    error: bool = True
    error_code: str
    message: str
    timestamp: str

class SuccessResponse(BaseModel):
    """Success response model"""
    error: bool = False
    message: str
    data: Any
    timestamp: str

class WebhookEvent(BaseModel):
    """Clerk webhook event model"""
    type: str
    data: Dict[str, Any]

class UserRiskSummary(BaseModel):
    """User risk summary for admin dashboard"""
    id: str
    email: str
    name: str = None
    role: str
    risk_score: float = None
    last_updated: str = None
    total_emails_sent: int = None
    total_external_emails: int = None
    total_attachments: int = None
    avg_email_size: float = None

class UserDetail(BaseModel):
    """Detailed user information"""
    id: str
    email: str
    name: str = None
    role: str
    score: float = None
    top_risk_factors: List[str] = []
    recommendations: List[str] = []
    last_updated: str = None

class AlertResponse(BaseModel):
    """Alert response model"""
    id: str
    user_id: str
    user_email: str
    user_name: str
    alert_type: str
    severity: str
    title: str
    description: str
    metadata: Dict[str, Any]
    status: str
    acknowledged_by: Optional[str] = None
    acknowledged_at: Optional[str] = None
    resolved_by: Optional[str] = None
    resolved_at: Optional[str] = None
    created_at: str
    updated_at: str

class AlertsListResponse(BaseModel):
    """Alerts list response model"""
    alerts: List[AlertResponse]
    total_count: int
    page: int
    limit: int
    has_more: bool

class AlertCountsResponse(BaseModel):
    """Alert counts summary response"""
    total: int
    active: int
    high_priority: int
    unacknowledged: int

class AlertActionRequest(BaseModel):
    """Alert action request model"""
    action: str = Field(..., description="Action to perform: acknowledge or resolve")

class MyRiskScore(BaseModel):
    """Employee's personal risk score"""
    score: float
    risk_level: str
    generic_recommendations: List[str]
    last_updated: str = None

class PageVisitRequest(BaseModel):
    """Page visit logging request"""
    page_path: str = Field(..., min_length=1, max_length=255)

class UserFeatureResponse(BaseModel):
    """User feature data for DB admin interface"""
    id: str
    user_id: str
    user_email: str
    user_name: str = None
    O: int
    C: int
    E: int
    A: int
    N: int
    total_external_emails: int
    total_emails_sent: int
    total_attachments: int
    avg_email_size: float
    created_at: str
    updated_at: str

class UserFeatureUpdateRequest(BaseModel):
    """Request model for updating user features"""
    O: int = Field(..., ge=15, le=50, description="Openness score (15-50)")
    C: int = Field(..., ge=15, le=50, description="Conscientiousness score (15-50)")
    E: int = Field(..., ge=15, le=50, description="Extraversion score (15-50)")
    A: int = Field(..., ge=15, le=50, description="Agreeableness score (15-50)")
    N: int = Field(..., ge=15, le=50, description="Neuroticism score (15-50)")
    total_external_emails: int = Field(..., ge=0, description="Total external emails sent")
    total_emails_sent: int = Field(..., ge=0, description="Total emails sent")
    total_attachments: int = Field(..., ge=0, description="Total attachments sent")
    avg_email_size: float = Field(..., ge=0, description="Average email size in bytes")

# Application lifespan management
@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager
    Handles startup and shutdown events
    """
    # Startup
    logger.info("Starting Insider Threat Dashboard API...")
    
    try:
        # Initialize ML pipeline
        logger.info("Initializing ML pipeline...")
        try:
            initialize_ml_pipeline()
            logger.info("ML pipeline initialized successfully")
        except Exception as ml_error:
            logger.warning(f"ML pipeline initialization failed: {str(ml_error)}")
            logger.info("API will continue without ML pipeline functionality")
        
        # Test Supabase connection
        logger.info("Testing Supabase connection...")
        supabase_client = get_supabase_client()
        if supabase_client.health_check():
            logger.info("Supabase connection successful")
        else:
            logger.warning("Supabase connection test failed")
        
        logger.info("API startup completed successfully")
        
    except Exception as e:
        logger.error(f"Error during startup: {str(e)}")
        # Don't raise here to allow the app to start even if some services are down
    
    yield
    
    # Shutdown
    logger.info("Shutting down Insider Threat Dashboard API...")

# Create FastAPI application
def create_app() -> FastAPI:
    """
    Create and configure the FastAPI application
    
    Returns:
        Configured FastAPI application
    """
    settings = get_settings()
    
    app = FastAPI(
        title="Insider Threat Dashboard API",
        description="REST API for the Insider Threat Predictive Risk Scoring Dashboard",
        version="1.0.0",
        docs_url="/docs" if settings.DEBUG else None,
        redoc_url="/redoc" if settings.DEBUG else None,
        lifespan=lifespan
    )
    
    # Add CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.ALLOWED_ORIGINS,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE"],
        allow_headers=["*"],
    )
    
    return app

# Create app instance
app = create_app()

# Helper function for dynamic risk score updates
async def increase_user_risk_score(user_id: str, increase_amount: float, reason: str) -> bool:
    """
    Increase a user's risk score by the specified amount
    
    Args:
        user_id: Database user ID
        increase_amount: Amount to increase the risk score by
        reason: Reason for the increase (for logging)
        
    Returns:
        True if successful, False otherwise
    """
    try:
        supabase_client = get_supabase_client()
        
        # Get current risk score
        current_response = supabase_client.client.table('risk_scores').select('*').eq('user_id', user_id).execute()
        
        if not current_response.data:
            logger.warning(f"No risk score found for user {user_id}, cannot increase")
            return False
        
        current_record = current_response.data[0]
        current_score = current_record.get('score', 0.0)
        new_score = min(50.0, current_score + increase_amount)  # Cap at 50
        
        # Update the risk score
        update_data = {
            'score': new_score,
            'last_updated': get_current_timestamp().isoformat()
        }
        
        # Add the reason to top risk factors if it's not already there
        current_factors = current_record.get('top_risk_factors', [])
        if reason not in current_factors:
            current_factors.insert(0, reason)  # Add at the beginning
            # Keep only top 5 factors
            update_data['top_risk_factors'] = current_factors[:5]
        
        # Update recommendations based on new score
        if new_score > 30:
            update_data['recommendations'] = [
                "Immediate security review required",
                "Monitor all system access closely", 
                "Restrict access to sensitive systems",
                "Mandatory security training",
                "Regular behavioral assessment"
            ]
        elif new_score > 20:
            update_data['recommendations'] = [
                "Enhanced monitoring recommended",
                "Review recent activities",
                "Additional security training",
                "Limit access to sensitive data",
                "Regular check-ins with security team"
            ]
        
        response = supabase_client.client.table('risk_scores').update(update_data).eq('user_id', user_id).execute()
        
        if response.data:
            logger.info(f"Updated risk score for user {user_id}: {current_score} -> {new_score} (reason: {reason})")
            
            # Generate alert if increase is significant
            try:
                await risk_monitor.check_risk_increase(user_id, current_score, new_score, reason)
            except Exception as alert_error:
                logger.error(f"Failed to generate alert for risk increase: {str(alert_error)}")
                # Don't fail the whole operation if alert generation fails
            
            # Send email notification if risk score exceeds 40
            if new_score >= 40.0:
                try:
                    # Get user details for email
                    user_response = supabase_client.client.table('users').select('email, name').eq('id', user_id).execute()
                    if user_response.data:
                        user_data = user_response.data[0]
                        user_email = user_data.get('email', 'Unknown')
                        user_name = user_data.get('name', 'Unknown')
                        
                        # Get current risk factors
                        risk_factors = update_data.get('top_risk_factors', ['High risk activity detected'])
                        
                        # Send email alert
                        email_service = get_email_service()
                        email_service.send_high_risk_alert(user_email, user_name, new_score, risk_factors)
                        
                        logger.warning(f"HIGH RISK EMAIL ALERT sent for user {user_email} (score: {new_score})")
                        
                except Exception as email_error:
                    logger.error(f"Failed to send high risk email alert: {str(email_error)}")
                    # Don't fail the whole operation if email fails
            
            return True
        else:
            logger.error(f"Failed to update risk score for user {user_id}")
            return False
            
    except Exception as e:
        logger.error(f"Error increasing risk score for user {user_id}: {str(e)}")
        return False

# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """
    Global exception handler for unhandled errors
    
    Args:
        request: FastAPI request object
        exc: Exception that occurred
        
    Returns:
        JSON error response
    """
    logger.error(f"Unhandled exception on {request.method} {request.url}: {str(exc)}")
    
    return JSONResponse(
        status_code=500,
        content=create_error_response(
            message="Internal server error",
            error_code="INTERNAL_SERVER_ERROR"
        )
    )

# Health check endpoint
@app.get("/health", response_model=HealthResponse)
async def health_check():
    """
    Health check endpoint
    
    Returns:
        Health status of the API and its dependencies
    """
    try:
        services = {}
        
        # Check Supabase connection
        try:
            supabase_client = get_supabase_client()
            services["supabase"] = supabase_client.health_check()
        except Exception as e:
            logger.error(f"Supabase health check failed: {str(e)}")
            services["supabase"] = False
        
        # Check ML pipeline
        try:
            from ml_pipeline import get_ml_pipeline
            ml_pipeline = get_ml_pipeline()
            services["ml_pipeline"] = ml_pipeline is not None
        except Exception as e:
            logger.error(f"ML pipeline health check failed: {str(e)}")
            services["ml_pipeline"] = False
        
        # Determine overall status
        all_healthy = all(services.values())
        status = "healthy" if all_healthy else "degraded"
        
        from utils import get_current_timestamp, format_timestamp
        
        return HealthResponse(
            status=status,
            message="API is running",
            timestamp=format_timestamp(get_current_timestamp()),
            services=services
        )
        
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail="Health check failed"
        )

# Root endpoint
@app.get("/")
async def root():
    """
    Root endpoint
    
    Returns:
        API information
    """
    return create_success_response(
        data={
            "name": "Insider Threat Dashboard API",
            "version": "1.0.0",
            "status": "running"
        },
        message="Welcome to the Insider Threat Dashboard API"
    )

# Placeholder endpoints (will be implemented in subsequent tasks)

@app.post("/webhook/clerk")
async def clerk_webhook(request: Request, background_tasks: BackgroundTasks):
    """
    Clerk webhook endpoint for user synchronization
    
    Handles user.created, user.updated, and user.deleted events from Clerk.
    Includes signature verification for security.
    
    Args:
        request: FastAPI request object containing webhook payload
        background_tasks: FastAPI background tasks for async processing
        
    Returns:
        JSON response indicating webhook processing status
    """
    try:
        # Get raw payload for signature verification
        raw_payload = await request.body()
        
        # Get signature from headers
        signature = request.headers.get("clerk-signature") or request.headers.get("Clerk-Signature")
        
        if not signature:
            logger.warning("Webhook received without signature")
            raise HTTPException(
                status_code=400,
                detail="Missing webhook signature"
            )
        
        # Get webhook handler
        webhook_handler = get_webhook_handler()
        
        # Verify signature
        if not webhook_handler.verify_webhook_signature(raw_payload, signature):
            logger.error("Webhook signature verification failed")
            raise HTTPException(
                status_code=401,
                detail="Invalid webhook signature"
            )
        
        # Parse JSON payload
        try:
            payload = await request.json()
        except Exception as e:
            logger.error(f"Failed to parse webhook JSON: {str(e)}")
            raise HTTPException(
                status_code=400,
                detail="Invalid JSON payload"
            )
        
        # Extract event type and data
        event_type = payload.get("type")
        event_data = payload.get("data", {})
        
        if not event_type:
            logger.error("Missing event type in webhook payload")
            raise HTTPException(
                status_code=400,
                detail="Missing event type"
            )
        
        logger.info(f"Received Clerk webhook: {event_type}")
        
        # Process the webhook event in background
        def process_webhook_background():
            """Background task to process webhook event"""
            try:
                result = webhook_handler.process_webhook_event(event_type, event_data)
                logger.info(f"Webhook processing result: {result}")
            except Exception as e:
                logger.error(f"Background webhook processing failed: {str(e)}")
        
        # Add background task
        background_tasks.add_task(process_webhook_background)
        
        # Return immediate response
        return create_success_response(
            data={
                "event_type": event_type,
                "status": "accepted",
                "message": "Webhook event queued for processing"
            },
            message="Webhook received and queued for processing"
        )
        
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        logger.error(f"Unexpected error in webhook endpoint: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail="Internal server error processing webhook"
        )

@app.get("/api/all_users", response_model=SuccessResponse)
async def get_all_users(current_user: AuthenticatedUser = Depends(get_current_admin_user)):
    """
    Admin endpoint to get all users with risk scores
    
    Returns a list of all users in the system with their current risk scores,
    formatted for the admin dashboard data table.
    
    Args:
        current_user: Current authenticated admin user
        
    Returns:
        JSON response with list of users and their risk information
        
    Raises:
        HTTPException: If database query fails or user is not admin
    """
    try:
        logger.info(f"Admin {current_user.email} requesting all users data")
        
        # Get all users with risk scores from database
        users_data = get_supabase_client().get_all_users_with_risk_scores()
        logger.info(f"Raw users_data from database: {len(users_data) if users_data else 0} records")
        
        if not users_data:
            logger.warning("No users data returned from database")
            return create_success_response(
                data={
                    "users": [],
                    "total_count": 0,
                    "admin_count": 0,
                    "employee_count": 0,
                    "users_with_scores": 0
                },
                message="No users found in database"
            )
        
        # Process and format the data for frontend
        formatted_users = []
        
        logger.info(f"Processing {len(users_data)} users for formatting")
        
        for i, user in enumerate(users_data):
            try:
                # Convert user to dict if it's not already
                if hasattr(user, '__dict__'):
                    user_dict = user.__dict__
                elif hasattr(user, '_asdict'):
                    user_dict = user._asdict()
                else:
                    user_dict = dict(user) if user else {}
                
                logger.debug(f"Processing user {i+1}/{len(users_data)}: {user_dict.get('email', 'Unknown')}")
                
                # Extract risk score information
                risk_scores = user_dict.get('risk_scores', {})
                risk_score = None
                last_updated = None
                
                if risk_scores and isinstance(risk_scores, dict):
                    risk_score = risk_scores.get('score')
                    last_updated = risk_scores.get('last_updated')
                
                # Extract user features information
                user_features = user_dict.get('user_features', {})
                activity_data = {
                    "total_emails_sent": None,
                    "total_external_emails": None,
                    "total_attachments": None,
                    "avg_email_size": None
                }
                
                if user_features and isinstance(user_features, dict):
                    activity_data = {
                        "total_emails_sent": user_features.get('total_emails_sent'),
                        "total_external_emails": user_features.get('total_external_emails'),
                        "total_attachments": user_features.get('total_attachments'),
                        "avg_email_size": user_features.get('avg_email_size')
                    }
                
                # Format user data for admin dashboard
                user_summary = {
                    "id": user_dict.get('id'),
                    "email": user_dict.get('email'),
                    "name": user_dict.get('name'),
                    "role": user_dict.get('role', 'employee'),
                    "risk_score": risk_score,
                    "last_updated": last_updated,
                    "created_at": user_dict.get('created_at'),
                    # Activity details
                    "total_emails_sent": activity_data["total_emails_sent"],
                    "total_external_emails": activity_data["total_external_emails"],
                    "total_attachments": activity_data["total_attachments"],
                    "avg_email_size": activity_data["avg_email_size"]
                }
            
                formatted_users.append(user_summary)
                logger.debug(f"Successfully processed user: {user_dict.get('email', 'Unknown')}")
                
            except Exception as user_error:
                user_email = 'Unknown'
                try:
                    if hasattr(user, '__dict__'):
                        user_email = user.__dict__.get('email', 'Unknown')
                    elif hasattr(user, '_asdict'):
                        user_email = user._asdict().get('email', 'Unknown')
                    else:
                        user_email = dict(user).get('email', 'Unknown') if user else 'Unknown'
                except:
                    user_email = 'Unknown'
                
                logger.error(f"Error processing user {i+1} ({user_email}): {str(user_error)}")
                # Continue processing other users instead of failing completely
                continue
        
        # Sort users by risk score (highest first), then by email
        formatted_users.sort(key=lambda x: (
            -(x['risk_score'] or 0),  # Negative for descending order, 0 for None
            x['email'] or ''
        ))
        
        logger.info(f"Returning {len(formatted_users)} users to admin {current_user.email}")
        
        return create_success_response(
            data={
                "users": formatted_users,
                "total_count": len(formatted_users),
                "admin_count": len([u for u in formatted_users if u['role'] == 'admin']),
                "employee_count": len([u for u in formatted_users if u['role'] == 'employee']),
                "users_with_scores": len([u for u in formatted_users if u['risk_score'] is not None])
            },
            message=f"Retrieved {len(formatted_users)} users successfully"
        )
        
    except Exception as e:
        logger.error(f"Error retrieving all users for admin {current_user.email}: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail="Failed to retrieve users data"
        )

@app.get("/api/my_score", response_model=SuccessResponse)
async def get_my_score(current_user: AuthenticatedUser = Depends(get_current_user)):
    """
    Employee endpoint to get personal risk score
    
    Returns the current user's risk score with generic security recommendations.
    Does not reveal specific risk factors to maintain employee privacy.
    
    Args:
        current_user: Current authenticated user (employee or admin)
        
    Returns:
        JSON response with user's risk score and generic recommendations
        
    Raises:
        HTTPException: If risk score not found or database query fails
    """
    try:
        logger.info(f"User {current_user.email} requesting personal risk score")
        
        # Get user's risk score from database
        risk_score_data = get_supabase_client().get_user_risk_score(current_user.database_user_id)
        
        if not risk_score_data:
            logger.warning(f"No risk score found for user {current_user.email}")
            # Return default response for users without risk scores
            return create_success_response(
                data={
                    "score": None,
                    "risk_level": "Unknown",
                    "generic_recommendations": [
                        "Complete your security training modules",
                        "Use strong, unique passwords for all accounts",
                        "Enable two-factor authentication where available",
                        "Be cautious when clicking links or downloading attachments",
                        "Report suspicious activities to the security team"
                    ],
                    "last_updated": None,
                    "status": "no_score_available",
                    "message": "Risk assessment not yet available. Please contact IT if you believe this is an error."
                },
                message="Personal risk information retrieved"
            )
        
        # Extract risk score information
        risk_score = risk_score_data.get('score')
        last_updated = risk_score_data.get('last_updated')
        
        # Determine risk level based on score
        settings = get_settings()
        risk_level = settings.get_risk_level(risk_score) if risk_score else "Unknown"
        
        # Generate generic security recommendations based on risk level
        # Note: We don't reveal specific risk factors to employees
        generic_recommendations = []
        
        if risk_level == "High":
            generic_recommendations = [
                "Schedule a security review with your manager",
                "Complete additional security awareness training",
                "Review and update your access permissions",
                "Use extra caution when handling sensitive information",
                "Consider using additional security tools like VPN",
                "Report any unusual system behavior immediately"
            ]
        elif risk_level == "Medium":
            generic_recommendations = [
                "Review your recent security practices",
                "Ensure all software is up to date",
                "Use strong passwords and enable 2FA",
                "Be cautious with email attachments and links",
                "Follow company data handling policies",
                "Complete your annual security training"
            ]
        else:  # Low or Unknown
            generic_recommendations = [
                "Continue following security best practices",
                "Keep your security knowledge up to date",
                "Use strong, unique passwords",
                "Enable two-factor authentication",
                "Stay vigilant against phishing attempts",
                "Report security concerns promptly"
            ]
        
        # Format response for employee dashboard
        response_data = {
            "score": risk_score,
            "risk_level": risk_level,
            "generic_recommendations": generic_recommendations,
            "last_updated": last_updated,
            "status": "score_available"
        }
        
        # Add friendly score interpretation
        if risk_score:
            if risk_score <= settings.LOW_RISK_THRESHOLD:
                score_interpretation = f"Your security score is {risk_score:.1f}/50 - Keep up the good work!"
            elif risk_score <= settings.MEDIUM_RISK_THRESHOLD:
                score_interpretation = f"Your security score is {risk_score:.1f}/50 - Consider reviewing the recommendations below."
            else:
                score_interpretation = f"Your security score is {risk_score:.1f}/50 - Please review the security recommendations and consider additional training."
            
            response_data["score_interpretation"] = score_interpretation
        
        logger.info(f"Returning risk score {risk_score} (level: {risk_level}) for user {current_user.email}")
        
        return create_success_response(
            data=response_data,
            message="Personal risk score retrieved successfully"
        )
        
    except Exception as e:
        logger.error(f"Error retrieving risk score for user {current_user.email}: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail="Failed to retrieve personal risk score"
        )

@app.get("/api/user_detail/{user_id}", response_model=SuccessResponse)
async def get_user_detail(
    user_id: str, 
    current_user: AuthenticatedUser = Depends(get_current_admin_user)
):
    """
    Admin endpoint to get detailed user information
    
    Returns comprehensive information about a specific user including
    their risk score, risk factors, and recommendations.
    
    Args:
        user_id: UUID of the user to retrieve details for
        current_user: Current authenticated admin user
        
    Returns:
        JSON response with detailed user information
        
    Raises:
        HTTPException: If user not found or database query fails
    """
    try:
        logger.info(f"Admin {current_user.email} requesting details for user {user_id}")
        
        # Get detailed user information from database
        user_detail = get_supabase_client().get_user_detail(user_id)
        
        if not user_detail:
            logger.warning(f"User {user_id} not found for admin {current_user.email}")
            raise HTTPException(
                status_code=404,
                detail="User not found"
            )
        
        # Extract risk score information
        risk_scores = user_detail.get('risk_scores', [])
        risk_info = {}
        
        if risk_scores and len(risk_scores) > 0:
            risk_data = risk_scores[0]
            risk_info = {
                "score": risk_data.get('score'),
                "top_risk_factors": risk_data.get('top_risk_factors', []),
                "recommendations": risk_data.get('recommendations', []),
                "last_updated": risk_data.get('last_updated')
            }
        else:
            risk_info = {
                "score": None,
                "top_risk_factors": [],
                "recommendations": [],
                "last_updated": None
            }
        
        # Format detailed user information
        detailed_user = {
            "id": user_detail.get('id'),
            "email": user_detail.get('email'),
            "name": user_detail.get('name'),
            "role": user_detail.get('role', 'employee'),
            "created_at": user_detail.get('created_at'),
            "risk_assessment": risk_info
        }
        
        logger.info(f"Returning detailed info for user {user_id} to admin {current_user.email}")
        
        return create_success_response(
            data=detailed_user,
            message="User details retrieved successfully"
        )
        
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        logger.error(f"Error retrieving user detail {user_id} for admin {current_user.email}: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail="Failed to retrieve user details"
        )

@app.post("/api/log_page_visit", response_model=SuccessResponse)
async def log_page_visit(
    visit_request: PageVisitRequest,
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Log a page visit for behavioral analysis
    
    Records when any authenticated user visits specific pages, particularly
    sensitive administrative pages, for insider threat detection.
    
    Args:
        visit_request: Page visit information
        current_user: Current authenticated user
        
    Returns:
        JSON response confirming the visit was logged
        
    Raises:
        HTTPException: If logging fails
    """
    try:
        logger.info(f"Logging page visit: {visit_request.page_path} for user {current_user.email}")
        
        # Insert page visit record
        visit_data = {
            'user_id': current_user.database_user_id,
            'page_path': visit_request.page_path
        }
        
        response = get_supabase_client().client.table('page_visits').insert(visit_data).execute()
        
        if not response.data:
            raise Exception("Failed to log page visit - no data returned")
        
        # Log for security monitoring (especially for sensitive pages)
        if '/db-admin' in visit_request.page_path:
            logger.warning(f"DB Admin page access by user {current_user.email} ({current_user.role})")
            
            # Generate alert for sensitive page access
            try:
                from fastapi import Request
                request = visit_request  # We don't have access to the actual request object here
                await page_monitor.check_page_access(
                    user_id=current_user.database_user_id,
                    page_path=visit_request.page_path,
                    user_agent="",  # We'd need to pass this from the frontend
                    ip_address=""   # We'd need to pass this from the frontend
                )
            except Exception as alert_error:
                logger.error(f"Failed to generate alert for page access: {str(alert_error)}")
            
            # Increase risk score by 2 for accessing sensitive DB admin page
            try:
                await increase_user_risk_score(current_user.database_user_id, 2.0, "DB Admin Page Access")
                logger.info(f"Increased risk score by 2 for user {current_user.email} due to DB admin access")
            except Exception as risk_error:
                logger.error(f"Failed to increase risk score for user {current_user.email}: {str(risk_error)}")
                # Don't fail the page visit logging if risk score update fails
        
        return create_success_response(
            data={
                "page_path": visit_request.page_path,
                "user_id": current_user.database_user_id,
                "timestamp": response.data[0].get('visit_timestamp')
            },
            message="Page visit logged successfully"
        )
        
    except Exception as e:
        logger.error(f"Error logging page visit for user {current_user.email}: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail="Failed to log page visit"
        )

@app.get("/api/db_admin/features", response_model=SuccessResponse)
async def get_user_features(
    current_user: AuthenticatedUser = Depends(get_current_user),
    limit: int = 100,
    offset: int = 0
):
    """
    Get all user features for DB admin interface
    
    Accessible to all authenticated users. Returns user feature data
    for database administration purposes.
    
    Args:
        current_user: Current authenticated user
        limit: Maximum number of records to return (default: 100)
        offset: Number of records to skip (default: 0)
        
    Returns:
        JSON response with user features data
        
    Raises:
        HTTPException: If database query fails
    """
    try:
        logger.info(f"User {current_user.email} accessing DB admin features (limit: {limit}, offset: {offset})")
        
        # Query user features with user information
        response = get_supabase_client().client.table('user_features').select(
            'id, user_id, o, c, e, a, n, total_external_emails, total_emails_sent, '
            'total_attachments, avg_email_size, created_at, updated_at, '
            'users(email, name)'
        ).range(offset, offset + limit - 1).order('created_at', desc=True).execute()
        
        if not response.data:
            return create_success_response(
                data={
                    "features": [],
                    "total_count": 0,
                    "limit": limit,
                    "offset": offset
                },
                message="No user features found"
            )
        
        # Format the data for frontend
        formatted_features = []
        for feature in response.data:
            user_info = feature.get('users', {})
            formatted_feature = {
                "id": feature.get('id'),
                "user_id": feature.get('user_id'),
                "user_email": user_info.get('email', 'Unknown'),
                "user_name": user_info.get('name'),
                "O": feature.get('o'),  # Map lowercase to uppercase for frontend
                "C": feature.get('c'),
                "E": feature.get('e'),
                "A": feature.get('a'),
                "N": feature.get('n'),
                "total_external_emails": feature.get('total_external_emails'),
                "total_emails_sent": feature.get('total_emails_sent'),
                "total_attachments": feature.get('total_attachments'),
                "avg_email_size": feature.get('avg_email_size'),
                "created_at": feature.get('created_at'),
                "updated_at": feature.get('updated_at')
            }
            formatted_features.append(formatted_feature)
        
        # Get total count for pagination
        count_response = get_supabase_client().client.table('user_features').select(
            'id', count='exact'
        ).execute()
        total_count = count_response.count if count_response.count else len(formatted_features)
        
        logger.info(f"Returning {len(formatted_features)} user features to {current_user.email}")
        
        return create_success_response(
            data={
                "features": formatted_features,
                "total_count": total_count,
                "limit": limit,
                "offset": offset,
                "has_more": total_count > offset + len(formatted_features)
            },
            message=f"Retrieved {len(formatted_features)} user features successfully"
        )
        
    except Exception as e:
        logger.error(f"Error retrieving user features for {current_user.email}: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail="Failed to retrieve user features"
        )

@app.put("/api/db_admin/features/{feature_id}", response_model=SuccessResponse)
async def update_user_feature(
    feature_id: str,
    update_request: UserFeatureUpdateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Update a specific user feature record
    
    Accessible to all authenticated users. Updates user feature data
    and logs the modification for audit purposes.
    
    Args:
        feature_id: UUID of the user feature record to update
        update_request: Updated feature data
        current_user: Current authenticated user
        
    Returns:
        JSON response with updated feature data
        
    Raises:
        HTTPException: If feature not found or update fails
    """
    try:
        logger.info(f"User {current_user.email} updating user feature {feature_id}")
        
        # Validate that the feature exists
        existing_response = get_supabase_client().client.table('user_features').select(
            'id, user_id, users(email)'
        ).eq('id', feature_id).execute()
        
        if not existing_response.data or len(existing_response.data) == 0:
            logger.warning(f"Feature {feature_id} not found for update by {current_user.email}")
            raise HTTPException(
                status_code=404,
                detail="User feature record not found"
            )
        
        existing_feature = existing_response.data[0]
        target_user_email = existing_feature.get('users', {}).get('email', 'Unknown')
        
        # Prepare update data (map uppercase to lowercase for database)
        update_data = {
            'o': update_request.O,
            'c': update_request.C,
            'e': update_request.E,
            'a': update_request.A,
            'n': update_request.N,
            'total_external_emails': update_request.total_external_emails,
            'total_emails_sent': update_request.total_emails_sent,
            'total_attachments': update_request.total_attachments,
            'avg_email_size': update_request.avg_email_size
        }
        
        # Update the feature record
        response = get_supabase_client().client.table('user_features').update(
            update_data
        ).eq('id', feature_id).execute()
        
        if not response.data or len(response.data) == 0:
            raise Exception("Update operation failed - no data returned")
        
        updated_feature = response.data[0]
        
        # Log the modification for security audit
        logger.warning(f"User feature modified: {feature_id} (target user: {target_user_email}) by {current_user.email}")
        
        return create_success_response(
            data={
                "id": updated_feature.get('id'),
                "user_id": updated_feature.get('user_id'),
                "updated_fields": list(update_data.keys()),
                "updated_at": updated_feature.get('updated_at')
            },
            message=f"User feature {feature_id} updated successfully"
        )
        
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        logger.error(f"Error updating user feature {feature_id} by {current_user.email}: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail="Failed to update user feature"
        )

@app.delete("/api/db_admin/features/{feature_id}", response_model=SuccessResponse)
async def delete_user_feature(
    feature_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Delete a specific user feature record
    
    Accessible to all authenticated users. Deletes user feature data
    and logs the deletion for audit purposes.
    
    Args:
        feature_id: UUID of the user feature record to delete
        current_user: Current authenticated user
        
    Returns:
        JSON response confirming deletion
        
    Raises:
        HTTPException: If feature not found or deletion fails
    """
    try:
        logger.info(f"User {current_user.email} deleting user feature {feature_id}")
        
        # Get feature info before deletion for logging
        existing_response = get_supabase_client().client.table('user_features').select(
            'id, user_id, users(email, name)'
        ).eq('id', feature_id).execute()
        
        if not existing_response.data or len(existing_response.data) == 0:
            logger.warning(f"Feature {feature_id} not found for deletion by {current_user.email}")
            raise HTTPException(
                status_code=404,
                detail="User feature record not found"
            )
        
        existing_feature = existing_response.data[0]
        target_user_info = existing_feature.get('users', {})
        target_user_email = target_user_info.get('email', 'Unknown')
        target_user_name = target_user_info.get('name', 'Unknown')
        
        # Delete the feature record
        response = get_supabase_client().client.table('user_features').delete().eq(
            'id', feature_id
        ).execute()
        
        if not response.data or len(response.data) == 0:
            raise Exception("Delete operation failed - no data returned")
        
        # Log the deletion for security audit
        logger.warning(f"User feature deleted: {feature_id} (target user: {target_user_name} <{target_user_email}>) by {current_user.email}")
        
        return create_success_response(
            data={
                "deleted_feature_id": feature_id,
                "target_user_email": target_user_email,
                "target_user_name": target_user_name,
                "deleted_by": current_user.email,
                "deleted_at": response.data[0].get('updated_at') if response.data else None
            },
            message=f"User feature {feature_id} deleted successfully"
        )
        
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        logger.error(f"Error deleting user feature {feature_id} by {current_user.email}: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail="Failed to delete user feature"
        )

# Monitoring endpoints
@app.get("/api/health/detailed", response_model=SuccessResponse)
async def get_detailed_health(current_user: AuthenticatedUser = Depends(get_current_admin_user)):
    """
    Admin endpoint to get detailed system health information
    
    Returns comprehensive health report including job execution history,
    database status, and ML pipeline health.
    
    Args:
        current_user: Current authenticated admin user
        
    Returns:
        JSON response with detailed health information
    """
    try:
        logger.info(f"Admin {current_user.email} requesting detailed health report")
        
        monitor = get_monitor()
        health_report = monitor.create_health_report()
        
        return create_success_response(
            data=health_report,
            message="Detailed health report generated successfully"
        )
        
    except Exception as e:
        logger.error(f"Error generating detailed health report: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail="Failed to generate health report"
        )

@app.get("/api/monitoring/jobs", response_model=SuccessResponse)
async def get_job_history(
    current_user: AuthenticatedUser = Depends(get_current_admin_user),
    limit: int = 50
):
    """
    Admin endpoint to get job execution history
    
    Args:
        current_user: Current authenticated admin user
        limit: Maximum number of job records to return
        
    Returns:
        JSON response with job execution history
    """
    try:
        logger.info(f"Admin {current_user.email} requesting job history (limit: {limit})")
        
        # Get job logs from database
        response = get_supabase_client().client.table('job_logs').select('*').order(
            'start_time', desc=True
        ).limit(limit).execute()
        
        job_logs = response.data if response.data else []
        
        return create_success_response(
            data={
                'jobs': job_logs,
                'total_count': len(job_logs)
            },
            message=f"Retrieved {len(job_logs)} job execution records"
        )
        
    except Exception as e:
        logger.error(f"Error retrieving job history: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail="Failed to retrieve job history"
        )

# Test endpoints for debugging (no authentication required)
@app.get("/api/test/my_score", response_model=SuccessResponse)
async def test_my_score():
    """Test endpoint to simulate my_score without authentication"""
    try:
        return create_success_response(
            data={
                "score": 25.5,
                "risk_level": "Medium",
                "generic_recommendations": [
                    "Review your recent security practices",
                    "Ensure all software is up to date",
                    "Use strong passwords and enable 2FA"
                ],
                "last_updated": "2024-10-25T10:00:00Z",
                "status": "score_available",
                "score_interpretation": "Your security score is 25.5/50 - Consider reviewing the recommendations below."
            },
            message="Test personal risk score retrieved successfully"
        )
    except Exception as e:
        logger.error(f"Error in test my_score endpoint: {str(e)}")
        raise HTTPException(status_code=500, detail="Test endpoint failed")

@app.get("/api/test/users", response_model=SuccessResponse)
async def test_users():
    """Test endpoint to simulate all_users without authentication"""
    try:
        test_users = [
            {
                "id": "test-user-1",
                "email": "test1@example.com",
                "name": "Test User 1",
                "role": "employee",
                "risk_score": 15.2,
                "last_updated": "2024-10-25T10:00:00Z",
                "created_at": "2024-10-20T10:00:00Z",
                "total_emails_sent": 150,
                "total_external_emails": 25,
                "total_attachments": 45,
                "avg_email_size": 2.5
            },
            {
                "id": "test-user-2",
                "email": "test2@example.com",
                "name": "Test User 2",
                "role": "employee",
                "risk_score": 35.8,
                "last_updated": "2024-10-25T10:00:00Z",
                "created_at": "2024-10-20T10:00:00Z",
                "total_emails_sent": 300,
                "total_external_emails": 75,
                "total_attachments": 120,
                "avg_email_size": 4.2
            }
        ]
        
        return create_success_response(
            data={
                "users": test_users,
                "total_count": len(test_users),
                "admin_count": 0,
                "employee_count": len(test_users),
                "users_with_scores": len(test_users)
            },
            message=f"Retrieved {len(test_users)} test users successfully"
        )
    except Exception as e:
        logger.error(f"Error in test users endpoint: {str(e)}")
        raise HTTPException(status_code=500, detail="Test endpoint failed")

# Alert Management Endpoints
@app.get("/api/alerts", response_model=SuccessResponse)
async def get_alerts(
    status: str = None,
    severity: str = None,
    alert_type: str = None,
    limit: int = 50,
    offset: int = 0,
    current_user: AuthenticatedUser = Depends(get_current_admin_user)
):
    """Get paginated alerts with optional filters"""
    try:
        logger.info(f"Admin {current_user.email} requesting alerts with filters: status={status}, severity={severity}, type={alert_type}")
        
        # Get alerts from service
        alerts = alert_service.get_alerts(
            status=status,
            severity=severity,
            alert_type=alert_type,
            limit=limit,
            offset=offset
        )
        
        # Convert to response format
        alert_responses = []
        for alert in alerts:
            alert_responses.append(AlertResponse(
                id=alert.id,
                user_id=alert.user_id,
                user_email=alert.user_email,
                user_name=alert.user_name,
                alert_type=alert.alert_type,
                severity=alert.severity,
                title=alert.title,
                description=alert.description,
                metadata=alert.metadata,
                status=alert.status,
                acknowledged_by=alert.acknowledged_by,
                acknowledged_at=alert.acknowledged_at,
                resolved_by=alert.resolved_by,
                resolved_at=alert.resolved_at,
                created_at=alert.created_at,
                updated_at=alert.updated_at
            ))
        
        # Calculate pagination info
        has_more = len(alerts) == limit
        page = (offset // limit) + 1
        
        response_data = AlertsListResponse(
            alerts=alert_responses,
            total_count=len(alerts),  # This is just the current page count
            page=page,
            limit=limit,
            has_more=has_more
        )
        
        return create_success_response(
            data=response_data.dict(),
            message=f"Retrieved {len(alerts)} alerts successfully"
        )
        
    except Exception as e:
        logger.error(f"Error retrieving alerts: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail="Failed to retrieve alerts"
        )

@app.get("/api/alerts/counts", response_model=SuccessResponse)
async def get_alert_counts(current_user: AuthenticatedUser = Depends(get_current_admin_user)):
    """Get alert summary counts"""
    try:
        logger.info(f"Admin {current_user.email} requesting alert counts")
        
        counts = alert_service.get_alert_counts()
        
        response_data = AlertCountsResponse(**counts)
        
        return create_success_response(
            data=response_data.dict(),
            message="Alert counts retrieved successfully"
        )
        
    except Exception as e:
        logger.error(f"Error retrieving alert counts: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail="Failed to retrieve alert counts"
        )

@app.get("/api/alerts/{alert_id}", response_model=SuccessResponse)
async def get_alert_details(
    alert_id: str,
    current_user: AuthenticatedUser = Depends(get_current_admin_user)
):
    """Get specific alert details"""
    try:
        logger.info(f"Admin {current_user.email} requesting details for alert {alert_id}")
        
        alert = alert_service.get_alert_by_id(alert_id)
        
        if not alert:
            raise HTTPException(status_code=404, detail="Alert not found")
        
        alert_response = AlertResponse(
            id=alert.id,
            user_id=alert.user_id,
            user_email=alert.user_email,
            user_name=alert.user_name,
            alert_type=alert.alert_type,
            severity=alert.severity,
            title=alert.title,
            description=alert.description,
            metadata=alert.metadata,
            status=alert.status,
            acknowledged_by=alert.acknowledged_by,
            acknowledged_at=alert.acknowledged_at,
            resolved_by=alert.resolved_by,
            resolved_at=alert.resolved_at,
            created_at=alert.created_at,
            updated_at=alert.updated_at
        )
        
        return create_success_response(
            data=alert_response.dict(),
            message="Alert details retrieved successfully"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving alert {alert_id}: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail="Failed to retrieve alert details"
        )

@app.put("/api/alerts/{alert_id}/acknowledge", response_model=SuccessResponse)
async def acknowledge_alert(
    alert_id: str,
    current_user: AuthenticatedUser = Depends(get_current_admin_user)
):
    """Acknowledge an alert"""
    try:
        logger.info(f"Admin {current_user.email} acknowledging alert {alert_id}")
        
        success = alert_service.acknowledge_alert(alert_id, current_user.database_user_id)
        
        if not success:
            raise HTTPException(status_code=404, detail="Alert not found or could not be acknowledged")
        
        return create_success_response(
            data={"alert_id": alert_id, "acknowledged_by": current_user.email},
            message="Alert acknowledged successfully"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error acknowledging alert {alert_id}: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail="Failed to acknowledge alert"
        )

@app.put("/api/alerts/{alert_id}/resolve", response_model=SuccessResponse)
async def resolve_alert(
    alert_id: str,
    current_user: AuthenticatedUser = Depends(get_current_admin_user)
):
    """Resolve an alert"""
    try:
        logger.info(f"Admin {current_user.email} resolving alert {alert_id}")
        
        success = alert_service.resolve_alert(alert_id, current_user.database_user_id)
        
        if not success:
            raise HTTPException(status_code=404, detail="Alert not found or could not be resolved")
        
        return create_success_response(
            data={"alert_id": alert_id, "resolved_by": current_user.email},
            message="Alert resolved successfully"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error resolving alert {alert_id}: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail="Failed to resolve alert"
        )

# Development server configuration
if __name__ == "__main__":
    settings = get_settings()
    
    uvicorn.run(
        "main:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=settings.DEBUG,
        log_level="info" if settings.DEBUG else "warning"
    )