"""
Utility functions for the Insider Threat Dashboard API

This module contains helper functions used across the application.
"""

import logging
import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional
from datetime import datetime, timezone

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

def setup_logger(name: str) -> logging.Logger:
    """
    Set up a logger with consistent formatting
    
    Args:
        name: Logger name
        
    Returns:
        Configured logger instance
    """
    logger = logging.getLogger(name)
    return logger

def validate_dataframe_schema(df: pd.DataFrame, required_columns: List[str]) -> bool:
    """
    Validate that a DataFrame has all required columns
    
    Args:
        df: DataFrame to validate
        required_columns: List of required column names
        
    Returns:
        True if all columns are present, False otherwise
    """
    missing_columns = set(required_columns) - set(df.columns)
    if missing_columns:
        logger = setup_logger(__name__)
        logger.error(f"Missing required columns: {missing_columns}")
        return False
    return True

def safe_float_conversion(value: Any, default: float = 0.0) -> float:
    """
    Safely convert a value to float with fallback
    
    Args:
        value: Value to convert
        default: Default value if conversion fails
        
    Returns:
        Float value or default
    """
    try:
        return float(value)
    except (ValueError, TypeError):
        return default

def safe_int_conversion(value: Any, default: int = 0) -> int:
    """
    Safely convert a value to int with fallback
    
    Args:
        value: Value to convert
        default: Default value if conversion fails
        
    Returns:
        Integer value or default
    """
    try:
        return int(value)
    except (ValueError, TypeError):
        return default

def get_current_timestamp() -> datetime:
    """
    Get current timestamp in UTC
    
    Returns:
        Current UTC timestamp
    """
    return datetime.now(timezone.utc)

def format_timestamp(dt: datetime) -> str:
    """
    Format datetime for API responses
    
    Args:
        dt: Datetime to format
        
    Returns:
        ISO formatted timestamp string
    """
    return dt.isoformat()

def calculate_percentile_bounds(values: np.ndarray, lower_percentile: float = 5.0, upper_percentile: float = 95.0) -> tuple:
    """
    Calculate percentile bounds for outlier detection
    
    Args:
        values: Array of values
        lower_percentile: Lower percentile bound
        upper_percentile: Upper percentile bound
        
    Returns:
        Tuple of (lower_bound, upper_bound)
    """
    lower_bound = np.percentile(values, lower_percentile)
    upper_bound = np.percentile(values, upper_percentile)
    return lower_bound, upper_bound

def normalize_to_range(values: np.ndarray, min_val: float, max_val: float) -> np.ndarray:
    """
    Normalize values to a specific range
    
    Args:
        values: Array of values to normalize
        min_val: Minimum value of target range
        max_val: Maximum value of target range
        
    Returns:
        Normalized array
    """
    # Handle edge case where all values are the same
    if np.all(values == values[0]):
        return np.full_like(values, (min_val + max_val) / 2)
    
    # Normalize to 0-1 range first
    normalized = (values - values.min()) / (values.max() - values.min())
    
    # Scale to target range
    scaled = min_val + normalized * (max_val - min_val)
    
    return scaled

def create_error_response(message: str, error_code: str = "INTERNAL_ERROR") -> Dict[str, Any]:
    """
    Create standardized error response
    
    Args:
        message: Error message
        error_code: Error code identifier
        
    Returns:
        Error response dictionary
    """
    return {
        "error": True,
        "error_code": error_code,
        "message": message,
        "timestamp": format_timestamp(get_current_timestamp())
    }

def create_success_response(data: Any, message: str = "Success") -> Dict[str, Any]:
    """
    Create standardized success response
    
    Args:
        data: Response data
        message: Success message
        
    Returns:
        Success response dictionary
    """
    return {
        "error": False,
        "message": message,
        "data": data,
        "timestamp": format_timestamp(get_current_timestamp())
    }

def batch_process_dataframe(df: pd.DataFrame, batch_size: int = 1000) -> List[pd.DataFrame]:
    """
    Split DataFrame into batches for processing
    
    Args:
        df: DataFrame to split
        batch_size: Size of each batch
        
    Returns:
        List of DataFrame batches
    """
    batches = []
    for i in range(0, len(df), batch_size):
        batch = df.iloc[i:i + batch_size].copy()
        batches.append(batch)
    
    return batches

def merge_batch_results(batch_results: List[pd.DataFrame]) -> pd.DataFrame:
    """
    Merge results from batch processing
    
    Args:
        batch_results: List of result DataFrames
        
    Returns:
        Merged DataFrame
    """
    if not batch_results:
        return pd.DataFrame()
    
    return pd.concat(batch_results, ignore_index=True)

def validate_risk_score(score: float, min_score: float = 5.0, max_score: float = 50.0) -> bool:
    """
    Validate that a risk score is within acceptable bounds
    
    Args:
        score: Risk score to validate
        min_score: Minimum acceptable score
        max_score: Maximum acceptable score
        
    Returns:
        True if score is valid, False otherwise
    """
    return min_score <= score <= max_score

def sanitize_user_input(input_str: str, max_length: int = 255) -> str:
    """
    Sanitize user input for security
    
    Args:
        input_str: Input string to sanitize
        max_length: Maximum allowed length
        
    Returns:
        Sanitized string
    """
    if not isinstance(input_str, str):
        return ""
    
    # Remove potentially dangerous characters
    sanitized = input_str.strip()
    
    # Limit length
    if len(sanitized) > max_length:
        sanitized = sanitized[:max_length]
    
    return sanitized

def extract_email_domain(email: str) -> Optional[str]:
    """
    Extract domain from email address
    
    Args:
        email: Email address
        
    Returns:
        Domain part of email or None if invalid
    """
    try:
        if '@' in email:
            return email.split('@')[1].lower()
        return None
    except (AttributeError, IndexError):
        return None

def is_admin_email(email: str, admin_email: str = "shaikraiyan2005@gmail.com") -> bool:
    """
    Check if email belongs to admin user
    
    Args:
        email: Email to check
        admin_email: Admin email address
        
    Returns:
        True if email is admin, False otherwise
    """
    return email.lower() == admin_email.lower()