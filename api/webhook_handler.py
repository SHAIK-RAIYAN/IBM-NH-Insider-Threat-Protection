"""
Clerk Webhook Handler

This module handles Clerk webhook events for user synchronization.
It processes user.created, user.updated, and user.deleted events.
"""

import hmac
import hashlib
import json
import logging
from typing import Dict, Any, Optional
from datetime import datetime

from config import get_settings
from utils import setup_logger, is_admin_email, get_current_timestamp
from supabase_client import get_supabase_client

logger = setup_logger(__name__)

class ClerkWebhookHandler:
    """
    Handles Clerk webhook events for user synchronization
    """
    
    def __init__(self):
        """Initialize the webhook handler"""
        self.settings = get_settings()
        self.supabase_client = get_supabase_client()
    
    def verify_webhook_signature(self, payload: bytes, signature: str) -> bool:
        """
        Verify the webhook signature from Clerk
        
        Args:
            payload: Raw webhook payload bytes
            signature: Signature from Clerk-Signature header
            
        Returns:
            True if signature is valid, False otherwise
        """
        try:
            if not self.settings.CLERK_WEBHOOK_SECRET:
                logger.warning("CLERK_WEBHOOK_SECRET not configured - skipping signature verification")
                return True  # Allow in development if secret not configured
            
            # Parse the signature header
            # Clerk sends signatures in format: v1,signature
            if not signature.startswith("v1,"):
                logger.error("Invalid signature format")
                return False
            
            expected_signature = signature[3:]  # Remove "v1," prefix
            
            # Calculate expected signature
            calculated_signature = hmac.new(
                self.settings.CLERK_WEBHOOK_SECRET.encode(),
                payload,
                hashlib.sha256
            ).hexdigest()
            
            # Compare signatures
            is_valid = hmac.compare_digest(expected_signature, calculated_signature)
            
            if not is_valid:
                logger.error("Webhook signature verification failed")
            
            return is_valid
            
        except Exception as e:
            logger.error(f"Error verifying webhook signature: {str(e)}")
            return False
    
    def extract_user_data(self, clerk_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Extract user data from Clerk webhook payload
        
        Args:
            clerk_data: Clerk user data from webhook
            
        Returns:
            Extracted user data or None if extraction fails
        """
        try:
            # Extract basic user information
            clerk_id = clerk_data.get("id")
            if not clerk_id:
                logger.error("Missing user ID in Clerk webhook data")
                return None
            
            # Extract email (handle different structures)
            email = None
            email_addresses = clerk_data.get("email_addresses", [])
            
            if email_addresses and len(email_addresses) > 0:
                # Find primary email or first email
                primary_email = None
                for email_obj in email_addresses:
                    if isinstance(email_obj, dict):
                        if email_obj.get("primary", False):
                            primary_email = email_obj.get("email_address")
                            break
                        elif not primary_email:  # Use first email as fallback
                            primary_email = email_obj.get("email_address")
                
                email = primary_email
            
            if not email:
                logger.error("No email address found in Clerk webhook data")
                return None
            
            # Extract names
            first_name = clerk_data.get("first_name", "")
            last_name = clerk_data.get("last_name", "")
            
            # Construct full name
            name_parts = []
            if first_name:
                name_parts.append(first_name)
            if last_name:
                name_parts.append(last_name)
            
            full_name = " ".join(name_parts) if name_parts else None
            
            # Determine role based on email
            role = "admin" if is_admin_email(email, self.settings.ADMIN_EMAIL) else "employee"
            
            # Create user data
            user_data = {
                "clerk_id": clerk_id,
                "email": email,
                "name": full_name,
                "role": role
            }
            
            logger.info(f"Extracted user data: {email} (role: {role})")
            return user_data
            
        except Exception as e:
            logger.error(f"Error extracting user data: {str(e)}")
            return None
    
    def handle_user_created(self, clerk_data: Dict[str, Any]) -> bool:
        """
        Handle user.created webhook event
        
        Args:
            clerk_data: Clerk user data
            
        Returns:
            True if successful, False otherwise
        """
        try:
            logger.info("Processing user.created event")
            
            # Extract user data
            user_data = self.extract_user_data(clerk_data)
            if not user_data:
                return False
            
            # Check if user already exists
            existing_user = self.supabase_client.get_user_by_clerk_id(user_data["clerk_id"])
            if existing_user:
                logger.info(f"User already exists: {user_data['email']}")
                # Update existing user instead
                return self.handle_user_updated(clerk_data)
            
            # Create new user
            created_user = self.supabase_client.create_or_update_user(user_data)
            
            if created_user:
                logger.info(f"Successfully created user: {user_data['email']} (role: {user_data['role']})")
                
                # Create default risk score and features for new user
                user_id = created_user.get('id')
                if user_id:
                    self.create_default_user_data(user_id, user_data['email'])
                
                # Log admin user creation
                if user_data["role"] == "admin":
                    logger.info(f"Admin user created: {user_data['email']}")
                
                return True
            else:
                logger.error(f"Failed to create user: {user_data['email']}")
                return False
                
        except Exception as e:
            logger.error(f"Error handling user.created event: {str(e)}")
            return False
    
    def handle_user_updated(self, clerk_data: Dict[str, Any]) -> bool:
        """
        Handle user.updated webhook event
        
        Args:
            clerk_data: Clerk user data
            
        Returns:
            True if successful, False otherwise
        """
        try:
            logger.info("Processing user.updated event")
            
            # Extract user data
            user_data = self.extract_user_data(clerk_data)
            if not user_data:
                return False
            
            # Update user
            updated_user = self.supabase_client.create_or_update_user(user_data)
            
            if updated_user:
                logger.info(f"Successfully updated user: {user_data['email']}")
                return True
            else:
                logger.error(f"Failed to update user: {user_data['email']}")
                return False
                
        except Exception as e:
            logger.error(f"Error handling user.updated event: {str(e)}")
            return False
    
    def handle_user_deleted(self, clerk_data: Dict[str, Any]) -> bool:
        """
        Handle user.deleted webhook event
        
        Args:
            clerk_data: Clerk user data
            
        Returns:
            True if successful, False otherwise
        """
        try:
            logger.info("Processing user.deleted event")
            
            clerk_id = clerk_data.get("id")
            if not clerk_id:
                logger.error("Missing user ID in user.deleted event")
                return False
            
            # Get user info before deletion for logging
            existing_user = self.supabase_client.get_user_by_clerk_id(clerk_id)
            user_email = existing_user.get("email", "unknown") if existing_user else "unknown"
            
            # Delete user
            success = self.supabase_client.delete_user_by_clerk_id(clerk_id)
            
            if success:
                logger.info(f"Successfully deleted user: {user_email}")
                return True
            else:
                logger.error(f"Failed to delete user: {user_email}")
                return False
                
        except Exception as e:
            logger.error(f"Error handling user.deleted event: {str(e)}")
            return False
    
    def create_default_user_data(self, user_id: str, email: str) -> bool:
        """
        Create default risk score and user features for a new user
        
        Args:
            user_id: User UUID
            email: User email for logging
            
        Returns:
            True if successful, False otherwise
        """
        try:
            import random
            from datetime import datetime
            
            logger.info(f"Creating default data for new user: {email}")
            
            current_time = get_current_timestamp().isoformat()
            
            # Create default risk score (0 for new users)
            risk_record = {
                'user_id': user_id,
                'score': 5.0,  # Start new users with minimum risk score
                'top_risk_factors': [
                    'New user - no activity history',
                    'Account recently created',
                    'Baseline security profile'
                ],
                'recommendations': [
                    'Complete security training modules',
                    'Set up two-factor authentication',
                    'Review company security policies',
                    'Use strong, unique passwords',
                    'Report suspicious activities'
                ],
                'last_updated': current_time
            }
            
            risk_response = self.supabase_client.client.table('risk_scores').insert(risk_record).execute()
            
            if not risk_response.data:
                logger.error(f"Failed to create risk score for {email}")
                return False
            
            logger.info(f"Created default risk score for {email}")
            
            # Create default user features
            features_record = {
                'user_id': user_id,
                'o': random.randint(20, 35),  # Openness (moderate)
                'c': random.randint(25, 40),  # Conscientiousness (moderate to high)
                'e': random.randint(20, 35),  # Extraversion (moderate)
                'a': random.randint(25, 40),  # Agreeableness (moderate to high)
                'n': random.randint(15, 30),  # Neuroticism (low to moderate)
                'total_emails_sent': random.randint(5, 25),  # Very low initial activity
                'total_external_emails': random.randint(1, 5),  # Minimal external emails
                'total_attachments': random.randint(0, 8),  # Few attachments
                'avg_email_size': round(random.uniform(4000, 10000), 2),  # Small emails
                'created_at': current_time,
                'updated_at': current_time
            }
            
            features_response = self.supabase_client.client.table('user_features').insert(features_record).execute()
            
            if not features_response.data:
                logger.error(f"Failed to create user features for {email}")
                return False
            
            logger.info(f"Created default user features for {email}")
            
            return True
            
        except Exception as e:
            logger.error(f"Error creating default data for user {email}: {str(e)}")
            return False
    
    def process_webhook_event(self, event_type: str, event_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process a webhook event
        
        Args:
            event_type: Type of webhook event
            event_data: Event data from webhook
            
        Returns:
            Processing result dictionary
        """
        try:
            logger.info(f"Processing webhook event: {event_type}")
            
            # Handle different event types
            if event_type == "user.created":
                success = self.handle_user_created(event_data)
            elif event_type == "user.updated":
                success = self.handle_user_updated(event_data)
            elif event_type == "user.deleted":
                success = self.handle_user_deleted(event_data)
            else:
                logger.warning(f"Unsupported webhook event type: {event_type}")
                return {
                    "success": False,
                    "message": f"Unsupported event type: {event_type}",
                    "event_type": event_type
                }
            
            return {
                "success": success,
                "message": f"Event {event_type} processed {'successfully' if success else 'with errors'}",
                "event_type": event_type,
                "timestamp": get_current_timestamp().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error processing webhook event {event_type}: {str(e)}")
            return {
                "success": False,
                "message": f"Error processing event: {str(e)}",
                "event_type": event_type,
                "timestamp": get_current_timestamp().isoformat()
            }

# Global webhook handler instance
_webhook_handler: Optional[ClerkWebhookHandler] = None

def get_webhook_handler() -> ClerkWebhookHandler:
    """Get the global webhook handler instance"""
    global _webhook_handler
    if _webhook_handler is None:
        _webhook_handler = ClerkWebhookHandler()
    return _webhook_handler