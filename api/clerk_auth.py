"""
Clerk Authentication Integration

This module provides JWT validation and user authentication using Clerk.
It includes middleware for protecting API routes and role-based authorization.
"""

import jwt
import logging
import httpx
from typing import Optional, Dict, Any
from datetime import datetime, timezone
from fastapi import HTTPException, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel

from config import get_settings
from utils import setup_logger, is_admin_email
from supabase_client import get_supabase_client

logger = setup_logger(__name__)

# Pydantic models for user data
class ClerkUser(BaseModel):
    """Clerk user model"""
    id: str  # Clerk user ID
    email: str
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    role: str = "employee"
    database_user_id: Optional[str] = None  # UUID from our database

class AuthenticatedUser(BaseModel):
    """Authenticated user with database information"""
    clerk_id: str
    email: str
    name: Optional[str] = None
    role: str
    database_user_id: str  # UUID from our database
    is_admin: bool = False

# HTTP Bearer token scheme
security = HTTPBearer(auto_error=False)

class ClerkAuthenticator:
    """
    Handles Clerk JWT validation and user authentication
    """
    
    def __init__(self):
        """Initialize the Clerk authenticator"""
        self.settings = get_settings()
        self.supabase_client = get_supabase_client()
        self._jwks_cache: Optional[Dict] = None
        self._jwks_cache_time: Optional[datetime] = None
        self._cache_duration = 3600  # 1 hour in seconds
    
    async def get_jwks(self) -> Dict:
        """
        Get JSON Web Key Set (JWKS) from Clerk
        
        Returns:
            JWKS dictionary
        """
        try:
            # Check cache first
            now = datetime.now(timezone.utc)
            if (self._jwks_cache and self._jwks_cache_time and 
                (now - self._jwks_cache_time).total_seconds() < self._cache_duration):
                return self._jwks_cache
            
            # Fetch JWKS from Clerk
            # Note: Replace with your actual Clerk instance URL
            jwks_url = "https://api.clerk.dev/v1/jwks"
            
            async with httpx.AsyncClient() as client:
                response = await client.get(jwks_url)
                response.raise_for_status()
                
                jwks = response.json()
                
                # Cache the result
                self._jwks_cache = jwks
                self._jwks_cache_time = now
                
                return jwks
                
        except Exception as e:
            logger.error(f"Failed to fetch JWKS: {str(e)}")
            # Return empty JWKS if fetch fails
            return {"keys": []}
    
    def decode_jwt_token(self, token: str) -> Optional[Dict[str, Any]]:
        """
        Decode and validate JWT token from Clerk
        
        Args:
            token: JWT token string
            
        Returns:
            Decoded token payload or None if invalid
        """
        try:
            # For development/testing, we'll use a simpler approach
            # In production, you should validate against Clerk's JWKS
            
            # Decode without verification for development
            # WARNING: This is not secure for production use
            if self.settings.DEBUG:
                logger.warning("JWT validation disabled in debug mode - NOT SECURE FOR PRODUCTION")
                try:
                    payload = jwt.decode(token, options={"verify_signature": False, "verify_exp": False})
                    logger.info(f"Successfully decoded JWT token for user: {payload.get('sub', 'unknown')}")
                    return payload
                except Exception as decode_error:
                    logger.error(f"Failed to decode JWT token even without verification: {str(decode_error)}")
                    # Try to extract basic info from token manually
                    try:
                        import base64
                        import json
                        # Split token and decode payload
                        parts = token.split('.')
                        if len(parts) >= 2:
                            # Add padding if needed
                            payload_part = parts[1]
                            padding = 4 - len(payload_part) % 4
                            if padding != 4:
                                payload_part += '=' * padding
                            
                            decoded_bytes = base64.urlsafe_b64decode(payload_part)
                            payload = json.loads(decoded_bytes.decode('utf-8'))
                            logger.info(f"Manually decoded JWT payload for user: {payload.get('sub', 'unknown')}")
                            return payload
                    except Exception as manual_error:
                        logger.error(f"Manual JWT decode also failed: {str(manual_error)}")
                    return None
            
            # Production JWT validation (requires proper Clerk setup)
            # This is a placeholder - implement proper JWKS validation
            try:
                # Attempt to decode with Clerk secret key
                payload = jwt.decode(
                    token,
                    self.settings.CLERK_SECRET_KEY,
                    algorithms=["HS256"],
                    options={"verify_exp": True}
                )
                return payload
            except jwt.InvalidTokenError:
                logger.warning("JWT validation failed - token may be invalid")
                return None
                
        except Exception as e:
            logger.error(f"Error decoding JWT token: {str(e)}")
            return None
    
    def extract_user_from_token(self, payload: Dict[str, Any]) -> Optional[ClerkUser]:
        """
        Extract user information from JWT payload
        
        Args:
            payload: Decoded JWT payload
            
        Returns:
            ClerkUser object or None if extraction fails
        """
        try:
            # Log the payload structure for debugging
            logger.info(f"Extracting user from JWT payload keys: {list(payload.keys())}")
            
            # Extract user information from Clerk JWT payload
            # The exact structure may vary based on your Clerk configuration
            
            user_id = payload.get("sub") or payload.get("user_id") or payload.get("userId")
            
            # Try multiple ways to get email
            email = (payload.get("email") or 
                    payload.get("email_address") or 
                    payload.get("emailAddress"))
            
            # Handle different payload structures for email
            if not email and "email_addresses" in payload:
                email_addresses = payload["email_addresses"]
                if email_addresses and len(email_addresses) > 0:
                    if isinstance(email_addresses[0], dict):
                        email = email_addresses[0].get("email_address")
                    else:
                        email = email_addresses[0]
            
            # Handle Clerk's specific structure
            if not email and "primaryEmailAddressId" in payload:
                # This is a Clerk-specific structure, try to find email in other fields
                for key, value in payload.items():
                    if "email" in key.lower() and isinstance(value, str) and "@" in value:
                        email = value
                        break
            
            # If still no email, check all string values for email pattern
            if not email:
                for key, value in payload.items():
                    if isinstance(value, str) and "@" in value and "." in value:
                        email = value
                        logger.info(f"Found email in field '{key}': {email}")
                        break
            
            if not user_id:
                logger.error(f"Missing user ID in JWT payload. Available keys: {list(payload.keys())}")
                return None
                
            if not email:
                logger.error(f"Missing email in JWT payload. Available keys: {list(payload.keys())}")
                logger.error(f"Full payload for debugging: {payload}")
                # For debugging, let's try to use the known admin email if this is the admin user
                if self.settings.DEBUG:
                    # Check if this might be the admin user based on user_id or other indicators
                    if "shaik" in str(payload).lower() or user_id == "user_33rcjrgbKmjLAX4CCQTSGE4Ukgb":
                        email = "shaikraiyan2005@gmail.com"
                        logger.warning(f"Using admin email for known user: {email}")
                    else:
                        email = f"user_{user_id}@example.com"
                        logger.warning(f"Using debug email: {email}")
                else:
                    return None
            
            # Extract names
            first_name = (payload.get("first_name") or 
                         payload.get("firstName") or 
                         payload.get("given_name") or "")
            last_name = (payload.get("last_name") or 
                        payload.get("lastName") or 
                        payload.get("family_name") or "")
            
            # Determine role based on email
            role = "admin" if is_admin_email(email, "shaikraiyan2005@gmail.com") else "employee"
            
            logger.info(f"Successfully extracted user: {email} (role: {role})")
            
            return ClerkUser(
                id=user_id,
                email=email,
                first_name=first_name,
                last_name=last_name,
                role=role
            )
            
        except Exception as e:
            logger.error(f"Error extracting user from token: {str(e)}")
            return None
    
    async def get_or_create_database_user(self, clerk_user: ClerkUser) -> Optional[AuthenticatedUser]:
        """
        Get or create user in database and return authenticated user
        
        Args:
            clerk_user: Clerk user information
            
        Returns:
            AuthenticatedUser with database information
        """
        try:
            # Try to get existing user
            db_user = self.supabase_client.get_user_by_clerk_id(clerk_user.id)
            
            if not db_user:
                # User doesn't exist, create new user
                logger.info(f"Creating new user in database: {clerk_user.email}")
                
                user_data = {
                    "clerk_id": clerk_user.id,
                    "email": clerk_user.email,
                    "name": f"{clerk_user.first_name or ''} {clerk_user.last_name or ''}".strip(),
                    "role": clerk_user.role
                }
                
                db_user = self.supabase_client.create_or_update_user(user_data)
                
                if not db_user:
                    logger.error(f"Failed to create user in database: {clerk_user.email}")
                    return None
            
            # Create authenticated user object
            full_name = db_user.get("name") or f"{clerk_user.first_name or ''} {clerk_user.last_name or ''}".strip()
            
            return AuthenticatedUser(
                clerk_id=clerk_user.id,
                email=clerk_user.email,
                name=full_name if full_name else None,
                role=db_user["role"],
                database_user_id=db_user["id"],
                is_admin=(db_user["role"] == "admin")
            )
            
        except Exception as e:
            logger.error(f"Error getting/creating database user: {str(e)}")
            return None
    
    async def authenticate_user(self, token: str) -> Optional[AuthenticatedUser]:
        """
        Authenticate user from JWT token
        
        Args:
            token: JWT token string
            
        Returns:
            AuthenticatedUser or None if authentication fails
        """
        try:
            # Decode JWT token
            payload = self.decode_jwt_token(token)
            if not payload:
                return None
            
            # Extract user information
            clerk_user = self.extract_user_from_token(payload)
            if not clerk_user:
                return None
            
            # Get or create database user
            authenticated_user = await self.get_or_create_database_user(clerk_user)
            if not authenticated_user:
                return None
            
            logger.info(f"User authenticated successfully: {authenticated_user.email}")
            return authenticated_user
            
        except Exception as e:
            logger.error(f"Authentication failed: {str(e)}")
            return None

# Global authenticator instance
_authenticator: Optional[ClerkAuthenticator] = None

def get_authenticator() -> ClerkAuthenticator:
    """Get the global authenticator instance"""
    global _authenticator
    if _authenticator is None:
        _authenticator = ClerkAuthenticator()
    return _authenticator

# FastAPI dependency functions

async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> AuthenticatedUser:
    """
    FastAPI dependency to get the current authenticated user
    
    Args:
        credentials: HTTP Bearer credentials
        
    Returns:
        AuthenticatedUser object
        
    Raises:
        HTTPException: If authentication fails
    """
    if not credentials:
        raise HTTPException(
            status_code=401,
            detail="Authorization header required",
            headers={"WWW-Authenticate": "Bearer"}
        )
    
    try:
        authenticator = get_authenticator()
        user = await authenticator.authenticate_user(credentials.credentials)
        
        if not user:
            raise HTTPException(
                status_code=401,
                detail="Invalid or expired token",
                headers={"WWW-Authenticate": "Bearer"}
            )
        
        return user
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Authentication error: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail="Authentication service error"
        )

async def get_current_admin_user(
    current_user: AuthenticatedUser = Depends(get_current_user)
) -> AuthenticatedUser:
    """
    FastAPI dependency to get the current user and verify admin role
    
    Args:
        current_user: Current authenticated user
        
    Returns:
        AuthenticatedUser object (admin only)
        
    Raises:
        HTTPException: If user is not an admin
    """
    if not current_user.is_admin:
        logger.warning(f"Non-admin user attempted to access admin endpoint: {current_user.email}")
        raise HTTPException(
            status_code=403,
            detail="Admin access required"
        )
    
    return current_user

async def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> Optional[AuthenticatedUser]:
    """
    FastAPI dependency to optionally get the current user (doesn't raise on failure)
    
    Args:
        credentials: HTTP Bearer credentials
        
    Returns:
        AuthenticatedUser object or None if not authenticated
    """
    if not credentials:
        return None
    
    try:
        authenticator = get_authenticator()
        user = await authenticator.authenticate_user(credentials.credentials)
        return user
        
    except Exception as e:
        logger.warning(f"Optional authentication failed: {str(e)}")
        return None

# Utility functions for role checking

def require_admin_role(user: AuthenticatedUser) -> None:
    """
    Utility function to check if user has admin role
    
    Args:
        user: Authenticated user
        
    Raises:
        HTTPException: If user is not an admin
    """
    if not user.is_admin:
        raise HTTPException(
            status_code=403,
            detail="Admin access required"
        )

def require_user_or_admin(user: AuthenticatedUser, target_user_id: str) -> None:
    """
    Utility function to check if user can access target user's data
    (user can access their own data, admin can access any data)
    
    Args:
        user: Authenticated user
        target_user_id: Target user's database ID
        
    Raises:
        HTTPException: If access is not allowed
    """
    if not user.is_admin and user.database_user_id != target_user_id:
        raise HTTPException(
            status_code=403,
            detail="Access denied - you can only access your own data"
        )

# Mock authentication for development/testing
class MockAuthenticator:
    """
    Mock authenticator for development and testing
    """
    
    def __init__(self):
        """Initialize mock authenticator"""
        self.settings = get_settings()
    
    async def create_mock_user(self, email: str, is_admin: bool = False) -> AuthenticatedUser:
        """
        Create a mock authenticated user for testing
        
        Args:
            email: User email
            is_admin: Whether user should be admin
            
        Returns:
            Mock AuthenticatedUser
        """
        role = "admin" if is_admin else "employee"
        
        return AuthenticatedUser(
            clerk_id=f"mock_clerk_{email.replace('@', '_').replace('.', '_')}",
            email=email,
            name=f"Mock User ({email})",
            role=role,
            database_user_id=f"mock_db_id_{email.replace('@', '_').replace('.', '_')}",
            is_admin=is_admin
        )

def get_mock_authenticator() -> MockAuthenticator:
    """Get mock authenticator for testing"""
    return MockAuthenticator()