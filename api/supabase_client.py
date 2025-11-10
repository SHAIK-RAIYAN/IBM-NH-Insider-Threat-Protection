"""
Supabase Client Configuration

This module provides a singleton Supabase client instance for database operations.
"""

import logging
from typing import Optional
from supabase import create_client, Client
from config import get_settings
from utils import setup_logger

logger = setup_logger(__name__)

class SupabaseClient:
    """
    Singleton Supabase client wrapper
    """
    
    _instance: Optional['SupabaseClient'] = None
    _client: Optional[Client] = None
    
    def __new__(cls) -> 'SupabaseClient':
        """Ensure singleton pattern"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        """Initialize the Supabase client if not already done"""
        if self._client is None:
            self._initialize_client()
    
    def _initialize_client(self) -> None:
        """Initialize the Supabase client"""
        try:
            settings = get_settings()
            
            if not settings.SUPABASE_URL:
                raise ValueError("SUPABASE_URL environment variable is required")
            
            if not settings.SUPABASE_SERVICE_ROLE_KEY:
                raise ValueError("SUPABASE_SERVICE_ROLE_KEY environment variable is required")
            
            # Create client with service role key for backend operations
            self._client = create_client(
                settings.SUPABASE_URL,
                settings.SUPABASE_SERVICE_ROLE_KEY
            )
            
            logger.info("Supabase client initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize Supabase client: {str(e)}")
            raise
    
    @property
    def client(self) -> Client:
        """
        Get the Supabase client instance
        
        Returns:
            Supabase client instance
            
        Raises:
            RuntimeError: If client is not initialized
        """
        if self._client is None:
            raise RuntimeError("Supabase client not initialized")
        return self._client
    
    def health_check(self) -> bool:
        """
        Perform a health check on the Supabase connection
        
        Returns:
            True if connection is healthy, False otherwise
        """
        try:
            # Simple query to test connection
            response = self.client.table('users').select('id').limit(1).execute()
            return True
        except Exception as e:
            logger.error(f"Supabase health check failed: {str(e)}")
            return False
    
    def get_user_by_clerk_id(self, clerk_id: str) -> Optional[dict]:
        """
        Get user by Clerk ID
        
        Args:
            clerk_id: Clerk user ID
            
        Returns:
            User record or None if not found
        """
        try:
            response = self.client.table('users').select('*').eq('clerk_id', clerk_id).execute()
            
            if response.data and len(response.data) > 0:
                return response.data[0]
            return None
            
        except Exception as e:
            logger.error(f"Error fetching user by clerk_id {clerk_id}: {str(e)}")
            return None
    
    def get_user_by_email(self, email: str) -> Optional[dict]:
        """
        Get user by email address
        
        Args:
            email: User email address
            
        Returns:
            User record or None if not found
        """
        try:
            response = self.client.table('users').select('*').eq('email', email).execute()
            
            if response.data and len(response.data) > 0:
                return response.data[0]
            return None
            
        except Exception as e:
            logger.error(f"Error fetching user by email {email}: {str(e)}")
            return None
    
    def create_or_update_user(self, user_data: dict) -> Optional[dict]:
        """
        Create or update a user record
        
        Args:
            user_data: User data dictionary
            
        Returns:
            Created/updated user record or None if failed
        """
        try:
            response = self.client.table('users').upsert(
                user_data,
                on_conflict='clerk_id'
            ).execute()
            
            if response.data and len(response.data) > 0:
                return response.data[0]
            return None
            
        except Exception as e:
            logger.error(f"Error creating/updating user: {str(e)}")
            return None
    
    def delete_user_by_clerk_id(self, clerk_id: str) -> bool:
        """
        Delete user by Clerk ID
        
        Args:
            clerk_id: Clerk user ID
            
        Returns:
            True if successful, False otherwise
        """
        try:
            response = self.client.table('users').delete().eq('clerk_id', clerk_id).execute()
            return True
            
        except Exception as e:
            logger.error(f"Error deleting user by clerk_id {clerk_id}: {str(e)}")
            return False
    
    def get_all_users_with_risk_scores(self) -> list:
        """
        Get all users with their risk scores and features (for admin dashboard)
        
        Returns:
            List of user records with risk scores and user features
        """
        try:
            # Join users, risk_scores, and user_features tables
            response = self.client.table('users').select(
                'id, email, name, role, created_at, '
                'risk_scores(score, top_risk_factors, recommendations, last_updated), '
                'user_features(total_emails_sent, total_external_emails, total_attachments, avg_email_size)'
            ).execute()
            
            return response.data if response.data else []
            
        except Exception as e:
            logger.error(f"Error fetching users with risk scores and features: {str(e)}")
            return []
    
    def get_user_risk_score(self, user_id: str) -> Optional[dict]:
        """
        Get risk score for a specific user
        
        Args:
            user_id: User UUID
            
        Returns:
            Risk score record or None if not found
        """
        try:
            response = self.client.table('risk_scores').select('*').eq('user_id', user_id).execute()
            
            if response.data and len(response.data) > 0:
                return response.data[0]
            return None
            
        except Exception as e:
            logger.error(f"Error fetching risk score for user {user_id}: {str(e)}")
            return None
    
    def get_user_detail(self, user_id: str) -> Optional[dict]:
        """
        Get detailed user information including risk score
        
        Args:
            user_id: User UUID
            
        Returns:
            User detail record or None if not found
        """
        try:
            # Get user basic info and risk score
            response = self.client.table('users').select(
                'id, email, name, role, '
                'risk_scores(score, top_risk_factors, recommendations, last_updated)'
            ).eq('id', user_id).execute()
            
            if response.data and len(response.data) > 0:
                return response.data[0]
            return None
            
        except Exception as e:
            logger.error(f"Error fetching user detail for {user_id}: {str(e)}")
            return None

# Global Supabase client instance
_supabase_client: Optional[SupabaseClient] = None

def get_supabase_client() -> SupabaseClient:
    """
    Get the global Supabase client instance
    
    Returns:
        SupabaseClient instance
    """
    global _supabase_client
    if _supabase_client is None:
        _supabase_client = SupabaseClient()
    return _supabase_client

def get_supabase() -> Client:
    """
    Get the raw Supabase client for direct operations
    
    Returns:
        Supabase Client instance
    """
    return get_supabase_client().client