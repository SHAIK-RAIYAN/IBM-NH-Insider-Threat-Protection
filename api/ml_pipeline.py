"""
ML Pipeline Service for Insider Threat Risk Scoring

This module handles the core machine learning functionality including:
- Loading pre-trained Isolation Forest model and StandardScaler
- Processing user features through the ML pipeline
- Converting anomaly scores to risk scores (5-50 range)
- Generating risk factors and recommendations
"""

import os
import logging
import numpy as np
import pandas as pd
import joblib
from typing import Dict, List, Tuple, Optional
from pathlib import Path

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Feature names in the exact order the model was trained on
# This order is critical for correct predictions
FEATURE_NAMES = [
    'O',  # Openness (OCEAN personality trait)
    'C',  # Conscientiousness
    'E',  # Extraversion
    'A',  # Agreeableness
    'N',  # Neuroticism
    'total_external_emails',
    'total_emails_sent',
    'total_attachments',
    'avg_email_size'
]

# Database column names (lowercase) to model feature names (uppercase) mapping
DB_TO_MODEL_MAPPING = {
    'o': 'O',
    'c': 'C', 
    'e': 'E',
    'a': 'A',
    'n': 'N',
    'total_external_emails': 'total_external_emails',
    'total_emails_sent': 'total_emails_sent',
    'total_attachments': 'total_attachments',
    'avg_email_size': 'avg_email_size'
}

# Risk factor descriptions for user-friendly display
RISK_FACTOR_DESCRIPTIONS = {
    'O': 'High Openness to Experience',
    'C': 'Low Conscientiousness',
    'E': 'High Extraversion',
    'A': 'Low Agreeableness',
    'N': 'High Neuroticism',
    'total_external_emails': 'High External Email Activity',
    'total_emails_sent': 'High Email Volume',
    'total_attachments': 'High Attachment Usage',
    'avg_email_size': 'Large Email Sizes'
}

# Recommendation templates based on risk factors
RECOMMENDATIONS = {
    'O': [
        "Monitor access to sensitive systems and data",
        "Implement additional approval workflows for system changes",
        "Provide security awareness training on data handling"
    ],
    'C': [
        "Implement stricter access controls and monitoring",
        "Require additional verification for sensitive operations",
        "Provide training on security protocols and procedures"
    ],
    'E': [
        "Monitor social interactions and information sharing",
        "Implement data loss prevention (DLP) controls",
        "Provide training on appropriate information sharing"
    ],
    'A': [
        "Enhance monitoring of collaborative activities",
        "Implement peer review processes for critical tasks",
        "Provide conflict resolution and team building training"
    ],
    'N': [
        "Provide stress management and support resources",
        "Implement additional monitoring during high-stress periods",
        "Offer employee assistance programs and counseling"
    ],
    'total_external_emails': [
        "Monitor and restrict external email communications",
        "Implement email encryption and DLP policies",
        "Review and approve external communication channels"
    ],
    'total_emails_sent': [
        "Monitor email patterns and content for anomalies",
        "Implement email archiving and retention policies",
        "Provide training on appropriate email usage"
    ],
    'total_attachments': [
        "Scan and monitor all email attachments",
        "Implement file transfer restrictions and monitoring",
        "Provide training on secure file sharing practices"
    ],
    'avg_email_size': [
        "Monitor large file transfers and email content",
        "Implement size restrictions on email attachments",
        "Review and approve large data transfers"
    ]
}

class MLPipeline:
    """
    Machine Learning Pipeline for Insider Threat Risk Scoring
    
    Handles model loading, feature processing, and risk score calculation
    """
    
    def __init__(self, models_path: str = None):
        """
        Initialize the ML pipeline with model loading
        
        Args:
            models_path: Path to directory containing model files
        """
        if models_path is None:
            # Try to find models directory relative to current working directory
            current_dir = Path.cwd()
            # Check if we're in the api directory
            if current_dir.name == "api":
                models_path = "../models"
            # Check if models directory exists in current directory
            elif (current_dir / "models").exists():
                models_path = "models"
            # Check if we need to go up one level
            elif (current_dir.parent / "models").exists():
                models_path = "../models"
            else:
                # Default fallback
                models_path = "models"
        
        self.models_path = Path(models_path)
        self.isolation_forest_model = None
        self.standard_scaler = None
        self._load_models()
    
    def _load_models(self) -> None:
        """Load the pre-trained Isolation Forest model and StandardScaler"""
        try:
            # Load Isolation Forest model
            model_path = self.models_path / "if_model.joblib"
            if not model_path.exists():
                raise FileNotFoundError(f"Model file not found: {model_path}")
            
            self.isolation_forest_model = joblib.load(model_path)
            logger.info(f"Successfully loaded Isolation Forest model from {model_path}")
            
            # Load StandardScaler
            scaler_path = self.models_path / "scaler.joblib"
            if not scaler_path.exists():
                raise FileNotFoundError(f"Scaler file not found: {scaler_path}")
            
            self.standard_scaler = joblib.load(scaler_path)
            logger.info(f"Successfully loaded StandardScaler from {scaler_path}")
            
            # Validate models are loaded
            if self.isolation_forest_model is None or self.standard_scaler is None:
                raise ValueError("Failed to load required models")
                
        except Exception as e:
            logger.error(f"Error loading models: {str(e)}")
            raise
    
    def validate_features(self, features_df: pd.DataFrame) -> pd.DataFrame:
        """
        Validate and prepare features DataFrame
        
        Args:
            features_df: DataFrame with user features (may have lowercase column names)
            
        Returns:
            Validated and ordered DataFrame with model-expected column names
            
        Raises:
            ValueError: If required features are missing or invalid
        """
        # Check if DataFrame is empty
        if features_df.empty:
            raise ValueError("Features DataFrame is empty")
        
        # Convert database column names to model feature names
        features_converted = features_df.copy()
        for db_col, model_col in DB_TO_MODEL_MAPPING.items():
            if db_col in features_converted.columns and db_col != model_col:
                features_converted[model_col] = features_converted[db_col]
                features_converted.drop(columns=[db_col], inplace=True)
        
        # Check for required columns
        missing_features = set(FEATURE_NAMES) - set(features_converted.columns)
        if missing_features:
            raise ValueError(f"Missing required features: {missing_features}")
        
        # Select and order features according to training order
        features_ordered = features_converted[FEATURE_NAMES].copy()
        
        # Check for missing values
        if features_ordered.isnull().any().any():
            logger.warning("Found missing values in features, filling with median")
            features_ordered = features_ordered.fillna(features_ordered.median())
        
        # Validate data types
        for col in FEATURE_NAMES:
            if not pd.api.types.is_numeric_dtype(features_ordered[col]):
                try:
                    features_ordered[col] = pd.to_numeric(features_ordered[col])
                except ValueError:
                    raise ValueError(f"Feature {col} contains non-numeric values")
        
        return features_ordered
    
    def calculate_risk_scores(self, features_df: pd.DataFrame) -> pd.DataFrame:
        """
        Calculate risk scores for users using the ML pipeline
        
        Args:
            features_df: DataFrame with columns matching FEATURE_NAMES plus 'user_id'
            
        Returns:
            DataFrame with columns: user_id, risk_score, scaled_features
            
        Raises:
            ValueError: If models are not loaded or features are invalid
        """
        if self.isolation_forest_model is None or self.standard_scaler is None:
            raise ValueError("Models not loaded. Call _load_models() first.")
        
        # Validate input features
        if 'user_id' not in features_df.columns:
            raise ValueError("Features DataFrame must include 'user_id' column")
        
        # Prepare features for processing
        user_ids = features_df['user_id'].copy()
        features_only = self.validate_features(features_df)
        
        try:
            # Scale features using the pre-trained scaler
            scaled_features = self.standard_scaler.transform(features_only)
            logger.info(f"Successfully scaled {len(scaled_features)} user feature sets")
            
            # Get anomaly scores from Isolation Forest
            # Note: Isolation Forest returns negative scores for anomalies
            anomaly_scores = self.isolation_forest_model.decision_function(scaled_features)
            
            # Convert anomaly scores to risk scores (5-50 range)
            # Lower anomaly scores (more negative) = higher risk
            risk_scores = self._convert_to_risk_scores(anomaly_scores)
            
            # Create result DataFrame
            result_df = pd.DataFrame({
                'user_id': user_ids,
                'risk_score': risk_scores,
                'scaled_features': [row.tolist() for row in scaled_features]
            })
            
            logger.info(f"Successfully calculated risk scores for {len(result_df)} users")
            return result_df
            
        except Exception as e:
            logger.error(f"Error calculating risk scores: {str(e)}")
            raise
    
    def _convert_to_risk_scores(self, anomaly_scores: np.ndarray) -> np.ndarray:
        """
        Convert Isolation Forest anomaly scores to risk scores (5-50 range)
        
        Args:
            anomaly_scores: Raw anomaly scores from Isolation Forest
            
        Returns:
            Risk scores in 5-50 range (higher = more risky)
        """
        # Isolation Forest scores are typically in range [-0.5, 0.5]
        # More negative scores indicate higher anomaly (higher risk)
        
        # Invert scores so higher values = higher risk
        inverted_scores = -anomaly_scores
        
        # Normalize to 0-1 range using percentile-based scaling
        # This ensures consistent scoring across different datasets
        min_percentile = np.percentile(inverted_scores, 5)  # 5th percentile
        max_percentile = np.percentile(inverted_scores, 95)  # 95th percentile
        
        # Clip and normalize
        clipped_scores = np.clip(inverted_scores, min_percentile, max_percentile)
        normalized_scores = (clipped_scores - min_percentile) / (max_percentile - min_percentile)
        
        # Scale to 5-50 range
        risk_scores = 5 + (normalized_scores * 45)
        
        # Ensure scores are within bounds
        risk_scores = np.clip(risk_scores, 5, 50)
        
        return risk_scores
    
    def get_recommendations(self, user_features_scaled: np.ndarray, risk_score: float) -> Dict:
        """
        Generate risk factors and recommendations for a user
        
        Args:
            user_features_scaled: Scaled feature values for the user
            risk_score: Calculated risk score for the user
            
        Returns:
            Dictionary with top_risk_factors and recommendations
        """
        try:
            # Identify top 3 most anomalous features
            # Higher absolute values in scaled features indicate more extreme values
            feature_importance = np.abs(user_features_scaled)
            top_indices = np.argsort(feature_importance)[-3:][::-1]  # Top 3, descending
            
            # Get risk factor names and descriptions
            top_risk_factors = []
            all_recommendations = []
            
            for idx in top_indices:
                feature_name = FEATURE_NAMES[idx]
                description = RISK_FACTOR_DESCRIPTIONS[feature_name]
                top_risk_factors.append(description)
                
                # Add recommendations for this risk factor
                factor_recommendations = RECOMMENDATIONS[feature_name]
                all_recommendations.extend(factor_recommendations)
            
            # Remove duplicates while preserving order
            unique_recommendations = []
            seen = set()
            for rec in all_recommendations:
                if rec not in seen:
                    unique_recommendations.append(rec)
                    seen.add(rec)
            
            # Limit to top 5 recommendations
            final_recommendations = unique_recommendations[:5]
            
            return {
                'top_risk_factors': top_risk_factors,
                'recommendations': final_recommendations
            }
            
        except Exception as e:
            logger.error(f"Error generating recommendations: {str(e)}")
            # Return default recommendations on error
            return {
                'top_risk_factors': ['General Risk Indicators'],
                'recommendations': [
                    'Implement additional security monitoring',
                    'Provide security awareness training',
                    'Review access permissions regularly'
                ]
            }


# Global ML pipeline instance
# This will be initialized when the module is imported
ml_pipeline: Optional[MLPipeline] = None

def initialize_ml_pipeline(models_path: str = None) -> None:
    """
    Initialize the global ML pipeline instance
    
    Args:
        models_path: Path to directory containing model files
    """
    global ml_pipeline
    try:
        ml_pipeline = MLPipeline(models_path)
        logger.info("ML Pipeline initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize ML Pipeline: {str(e)}")
        raise

def get_ml_pipeline() -> MLPipeline:
    """
    Get the global ML pipeline instance
    
    Returns:
        MLPipeline instance
        
    Raises:
        RuntimeError: If pipeline is not initialized
    """
    if ml_pipeline is None:
        raise RuntimeError("ML Pipeline not initialized. Call initialize_ml_pipeline() first.")
    return ml_pipeline

# Convenience functions for external use
def calculate_risk_scores(features_df: pd.DataFrame) -> pd.DataFrame:
    """
    Calculate risk scores using the global ML pipeline
    
    Args:
        features_df: DataFrame with user features
        
    Returns:
        DataFrame with risk scores
    """
    pipeline = get_ml_pipeline()
    return pipeline.calculate_risk_scores(features_df)

def get_recommendations(user_features_scaled: np.ndarray, risk_score: float) -> Dict:
    """
    Generate recommendations using the global ML pipeline
    
    Args:
        user_features_scaled: Scaled feature values
        risk_score: Risk score
        
    Returns:
        Dictionary with risk factors and recommendations
    """
    pipeline = get_ml_pipeline()
    return pipeline.get_recommendations(user_features_scaled, risk_score)