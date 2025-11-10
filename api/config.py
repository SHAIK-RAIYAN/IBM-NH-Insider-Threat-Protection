"""
Configuration settings for the Insider Threat Dashboard API

This module handles environment variables and application configuration.
"""

import os
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class Settings:
    """Application settings and configuration"""
    
    # Supabase Configuration
    SUPABASE_URL: str = os.getenv("SUPABASE_URL", "")
    SUPABASE_KEY: str = os.getenv("SUPABASE_KEY", "")  # This is the anon key
    SUPABASE_SERVICE_ROLE_KEY: str = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
    
    # Clerk Configuration
    CLERK_SECRET_KEY: str = os.getenv("CLERK_SECRET_KEY", "")
    CLERK_WEBHOOK_SECRET: str = os.getenv("CLERK_WEBHOOK_SECRET", "")
    
    # ML Models Configuration
    MODELS_PATH: str = os.getenv("MODELS_PATH", "./models")
    
    # API Configuration
    API_HOST: str = os.getenv("API_HOST", "0.0.0.0")
    API_PORT: int = int(os.getenv("API_PORT", "8000"))
    DEBUG: bool = os.getenv("DEBUG", "False").lower() == "true"
    
    # CORS Configuration
    ALLOWED_ORIGINS: list = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "https://localhost:3000"
    ]
    
    # Security Configuration
    SECRET_KEY: str = os.getenv("SECRET_KEY", "your-secret-key-change-in-production")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
    
    # Rate Limiting
    RATE_LIMIT_REQUESTS: int = int(os.getenv("RATE_LIMIT_REQUESTS", "100"))
    RATE_LIMIT_WINDOW: int = int(os.getenv("RATE_LIMIT_WINDOW", "60"))  # seconds
    
    # EmailJS Configuration (for sending emails)
    EMAILJS_SERVICE_ID: str = os.getenv("EMAILJS_SERVICE_ID", "")
    EMAILJS_TEMPLATE_ID: str = os.getenv("EMAILJS_TEMPLATE_ID", "")
    EMAILJS_PUBLIC_KEY: str = os.getenv("EMAILJS_PUBLIC_KEY", "")
    EMAILJS_PRIVATE_KEY: str = os.getenv("EMAILJS_PRIVATE_KEY", "")
    
    # Admin Configuration
    ADMIN_EMAIL: str = "shaikraiyan2005@gmail.com"
    
    # Risk Score Configuration
    MIN_RISK_SCORE: float = 5.0
    MAX_RISK_SCORE: float = 50.0
    
    # Risk Level Thresholds
    LOW_RISK_THRESHOLD: float = 20.0
    MEDIUM_RISK_THRESHOLD: float = 35.0
    # HIGH_RISK_THRESHOLD: anything above MEDIUM_RISK_THRESHOLD
    
    # Dynamic Risk Adjustment Configuration
    DB_ADMIN_VISIT_THRESHOLD: int = int(os.getenv("DB_ADMIN_VISIT_THRESHOLD", "10"))
    
    def validate(self) -> bool:
        """
        Validate that all required configuration is present
        
        Returns:
            True if configuration is valid, False otherwise
        """
        required_vars = [
            ("SUPABASE_URL", self.SUPABASE_URL),
            ("SUPABASE_KEY", self.SUPABASE_KEY),
            ("SUPABASE_SERVICE_ROLE_KEY", self.SUPABASE_SERVICE_ROLE_KEY),
            ("CLERK_SECRET_KEY", self.CLERK_SECRET_KEY),
        ]
        
        missing_vars = []
        for var_name, var_value in required_vars:
            if not var_value:
                missing_vars.append(var_name)
        
        if missing_vars:
            print(f"Missing required environment variables: {', '.join(missing_vars)}")
            return False
        
        # Check if models directory exists (try multiple paths)
        models_paths = [
            Path(self.MODELS_PATH),
            Path("../models"),
            Path("models"),
            Path("./models")
        ]
        
        models_found = False
        for models_path in models_paths:
            if models_path.exists():
                models_found = True
                break
        
        if not models_found:
            print(f"Models directory not found in any of these locations: {[str(p) for p in models_paths]}")
            return False
        
        return True
    
    def get_risk_level(self, risk_score: float) -> str:
        """
        Get risk level description based on score
        
        Args:
            risk_score: Risk score between MIN_RISK_SCORE and MAX_RISK_SCORE
            
        Returns:
            Risk level: 'Low', 'Medium', or 'High'
        """
        if risk_score < self.LOW_RISK_THRESHOLD:
            return "Low"
        elif risk_score < self.MEDIUM_RISK_THRESHOLD:
            return "Medium"
        else:
            return "High"

# Global settings instance
settings = Settings()

def get_settings() -> Settings:
    """Get the global settings instance"""
    return settings