"""
Create Sample Risk Scores for Testing

This script creates sample risk score data in the database for testing
the employee and admin dashboard endpoints.
"""

import sys
import json
import random
from pathlib import Path
from datetime import datetime, timezone, timedelta

# Add current directory to path for imports
sys.path.append(str(Path(__file__).parent))

from config import get_settings
from utils import setup_logger, get_current_timestamp
from supabase_client import get_supabase_client

logger = setup_logger(__name__)

def generate_risk_factors_and_recommendations(risk_score: float) -> tuple:
    """
    Generate sample risk factors and recommendations based on score
    
    Args:
        risk_score: Risk score (5-50)
        
    Returns:
        Tuple of (risk_factors, recommendations)
    """
    # Sample risk factors
    all_risk_factors = [
        "High External Email Activity",
        "Large Email Sizes", 
        "High Attachment Usage",
        "High Email Volume",
        "Low Conscientiousness",
        "High Openness to Experience",
        "High Neuroticism"
    ]
    
    # Sample recommendations
    all_recommendations = [
        "Monitor and restrict external email communications",
        "Implement email encryption and DLP policies", 
        "Scan and monitor all email attachments",
        "Provide training on appropriate email usage",
        "Implement stricter access controls and monitoring",
        "Provide security awareness training on data handling",
        "Monitor access to sensitive systems and data"
    ]
    
    # Select risk factors based on score level
    if risk_score >= 35:  # High risk
        num_factors = 3
        num_recommendations = 5
    elif risk_score >= 20:  # Medium risk
        num_factors = 2
        num_recommendations = 4
    else:  # Low risk
        num_factors = 1
        num_recommendations = 3
    
    # Randomly select factors and recommendations
    risk_factors = random.sample(all_risk_factors, min(num_factors, len(all_risk_factors)))
    recommendations = random.sample(all_recommendations, min(num_recommendations, len(all_recommendations)))
    
    return risk_factors, recommendations

def create_sample_risk_scores(num_users: int = 10) -> bool:
    """
    Create sample risk scores for testing
    
    Args:
        num_users: Number of sample users to create risk scores for
        
    Returns:
        True if successful, False otherwise
    """
    try:
        logger.info(f"Creating sample risk scores for {num_users} users...")
        
        supabase_client = get_supabase_client()
        
        # Get existing users from database
        response = supabase_client.client.table('users').select('id, email, role').execute()
        
        if not response.data:
            logger.error("No users found in database. Please create users first.")
            return False
        
        existing_users = response.data
        logger.info(f"Found {len(existing_users)} existing users")
        
        # Create sample risk scores
        risk_score_records = []
        current_time = get_current_timestamp().isoformat()
        
        # Use existing users or create for the requested number
        users_to_process = existing_users[:num_users] if len(existing_users) >= num_users else existing_users
        
        for user in users_to_process:
            user_id = user['id']
            email = user['email']
            role = user['role']
            
            # Generate risk score based on role (admins tend to have lower scores)
            if role == 'admin':
                risk_score = random.uniform(5, 25)  # Lower risk for admins
            else:
                risk_score = random.uniform(8, 45)  # Full range for employees
            
            # Generate risk factors and recommendations
            risk_factors, recommendations = generate_risk_factors_and_recommendations(risk_score)
            
            # Create risk score record
            risk_record = {
                'user_id': user_id,
                'score': round(risk_score, 1),
                'top_risk_factors': risk_factors,
                'recommendations': recommendations,
                'last_updated': current_time
            }
            
            risk_score_records.append(risk_record)
            
            logger.info(f"Generated risk score for {email}: {risk_record['score']} (factors: {len(risk_factors)})")
        
        # Insert risk scores into database
        logger.info(f"Inserting {len(risk_score_records)} risk score records...")
        
        response = supabase_client.client.table('risk_scores').upsert(
            risk_score_records,
            on_conflict='user_id'
        ).execute()
        
        if response.data:
            logger.info(f"Successfully created {len(response.data)} risk score records")
            
            # Display summary
            scores = [r['score'] for r in risk_score_records]
            logger.info(f"Risk score summary:")
            logger.info(f"  Min score: {min(scores):.1f}")
            logger.info(f"  Max score: {max(scores):.1f}")
            logger.info(f"  Average score: {sum(scores)/len(scores):.1f}")
            
            # Count by risk level
            settings = get_settings()
            low_count = len([s for s in scores if s < settings.LOW_RISK_THRESHOLD])
            medium_count = len([s for s in scores if settings.LOW_RISK_THRESHOLD <= s < settings.MEDIUM_RISK_THRESHOLD])
            high_count = len([s for s in scores if s >= settings.MEDIUM_RISK_THRESHOLD])
            
            logger.info(f"  Low risk: {low_count}")
            logger.info(f"  Medium risk: {medium_count}")
            logger.info(f"  High risk: {high_count}")
            
            return True
        else:
            logger.error("Failed to insert risk score records")
            return False
            
    except Exception as e:
        logger.error(f"Error creating sample risk scores: {str(e)}")
        return False

def create_sample_users_if_needed() -> bool:
    """
    Create sample users if none exist
    
    Returns:
        True if users exist or were created successfully
    """
    try:
        supabase_client = get_supabase_client()
        
        # Check if users exist
        response = supabase_client.client.table('users').select('id').execute()
        
        if response.data and len(response.data) > 0:
            logger.info(f"Found {len(response.data)} existing users")
            return True
        
        logger.info("No users found, creating sample users...")
        
        # Create sample users
        sample_users = [
            {
                'clerk_id': 'sample_admin_123',
                'email': get_settings().ADMIN_EMAIL,
                'name': 'Admin User',
                'role': 'admin'
            },
            {
                'clerk_id': 'sample_employee_1',
                'email': 'employee1@dtaa.com',
                'name': 'Employee One',
                'role': 'employee'
            },
            {
                'clerk_id': 'sample_employee_2', 
                'email': 'employee2@dtaa.com',
                'name': 'Employee Two',
                'role': 'employee'
            },
            {
                'clerk_id': 'sample_employee_3',
                'email': 'employee3@dtaa.com', 
                'name': 'Employee Three',
                'role': 'employee'
            },
            {
                'clerk_id': 'sample_employee_4',
                'email': 'employee4@dtaa.com',
                'name': 'Employee Four', 
                'role': 'employee'
            }
        ]
        
        response = supabase_client.client.table('users').insert(sample_users).execute()
        
        if response.data:
            logger.info(f"Created {len(response.data)} sample users")
            return True
        else:
            logger.error("Failed to create sample users")
            return False
            
    except Exception as e:
        logger.error(f"Error creating sample users: {str(e)}")
        return False

def main():
    """Main function"""
    print("Insider Threat Dashboard - Sample Risk Score Creator")
    print("=" * 50)
    
    try:
        # Validate configuration
        settings = get_settings()
        if not settings.validate():
            logger.error("Configuration validation failed")
            return False
        
        # Create sample users if needed
        if not create_sample_users_if_needed():
            logger.error("Failed to ensure users exist")
            return False
        
        # Create sample risk scores
        success = create_sample_risk_scores(num_users=10)
        
        if success:
            print("\n✅ Sample risk scores created successfully!")
            print("You can now test the dashboard endpoints:")
            print("  - python api/test_admin_endpoints.py")
            print("  - python api/test_employee_endpoint.py")
        else:
            print("\n❌ Failed to create sample risk scores")
        
        return success
        
    except Exception as e:
        logger.error(f"Sample risk score creation failed: {str(e)}")
        print(f"\n💥 Error: {str(e)}")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)