#!/usr/bin/env python3
"""
Database Seeding Script for Insider Threat Dashboard

This script populates the database with approximately 50 realistic sample employee users
and their associated features. It should be run once after initial user sign-ins.

Usage:
    python seed_database.py

Dependencies:
    pip install faker
"""

import sys
import os
import random
from typing import List, Dict, Any
from faker import Faker

# Add the api directory to the Python path
sys.path.append(os.path.join(os.path.dirname(__file__), 'api'))

from supabase_client import get_supabase_client
from config import get_settings
from utils import setup_logger

# Initialize logger and faker
logger = setup_logger(__name__)
fake = Faker()

# Configuration
NUM_USERS_TO_SEED = 50
MIN_EXISTING_USERS = 5  # Threshold to prevent re-seeding

def check_existing_users() -> int:
    """
    Check the number of existing users in the database (excluding admin)
    
    Returns:
        Number of non-admin users in the database
    """
    try:
        supabase = get_supabase_client()
        settings = get_settings()
        
        # Count users excluding the admin
        response = supabase.client.table('users').select('id').neq('email', settings.ADMIN_EMAIL).execute()
        
        user_count = len(response.data) if response.data else 0
        logger.info(f"Found {user_count} existing non-admin users in database")
        
        return user_count
        
    except Exception as e:
        logger.error(f"Error checking existing users: {str(e)}")
        raise

def generate_user_profile() -> Dict[str, Any]:
    """
    Generate a realistic user profile
    
    Returns:
        Dictionary containing user profile data
    """
    first_name = fake.first_name()
    last_name = fake.last_name()
    
    # Generate email based on name
    email_formats = [
        f"{first_name.lower()}.{last_name.lower()}@company.com",
        f"{first_name.lower()}{last_name.lower()}@company.com",
        f"{first_name[0].lower()}{last_name.lower()}@company.com",
        f"{first_name.lower()}{last_name[0].lower()}@company.com"
    ]
    
    email = random.choice(email_formats)
    
    return {
        'name': f"{first_name} {last_name}",
        'email': email,
        'first_name': first_name,
        'last_name': last_name
    }

def generate_user_features() -> Dict[str, Any]:
    """
    Generate realistic user features for the ML model
    
    Returns:
        Dictionary containing user features
    """
    # OCEAN personality scores (15-50 range as specified)
    ocean_scores = {
        'o': random.randint(15, 50),  # Openness
        'c': random.randint(15, 50),  # Conscientiousness
        'e': random.randint(15, 50),  # Extraversion
        'a': random.randint(15, 50),  # Agreeableness
        'n': random.randint(15, 50),  # Neuroticism
    }
    
    # Email behavior features (realistic ranges)
    total_emails_sent = random.randint(50, 2000)  # Total emails sent
    external_email_ratio = random.uniform(0.05, 0.4)  # 5-40% external emails
    total_external_emails = int(total_emails_sent * external_email_ratio)
    
    # Attachment behavior
    attachment_ratio = random.uniform(0.1, 0.6)  # 10-60% of emails have attachments
    total_attachments = int(total_emails_sent * attachment_ratio)
    
    # Average email size (in bytes) - realistic range
    avg_email_size = random.uniform(2000, 50000)  # 2KB to 50KB average
    
    email_features = {
        'total_emails_sent': total_emails_sent,
        'total_external_emails': total_external_emails,
        'total_attachments': total_attachments,
        'avg_email_size': round(avg_email_size, 2)
    }
    
    # Combine OCEAN and email features
    return {**ocean_scores, **email_features}

def create_user_in_database(user_profile: Dict[str, Any]) -> str:
    """
    Create a user in the database (simulating Clerk webhook process)
    
    Args:
        user_profile: User profile data
        
    Returns:
        User UUID from database
    """
    try:
        supabase = get_supabase_client()
        
        # Generate a fake clerk_id (simulating Clerk user creation)
        fake_clerk_id = f"user_{fake.uuid4()}"
        
        user_data = {
            'clerk_id': fake_clerk_id,
            'email': user_profile['email'],
            'name': user_profile['name'],
            'role': 'employee'  # All seeded users are employees
        }
        
        # Insert user into database
        response = supabase.client.table('users').insert(user_data).execute()
        
        if response.data and len(response.data) > 0:
            user_id = response.data[0]['id']
            logger.debug(f"Created user: {user_profile['email']} with ID: {user_id}")
            return user_id
        else:
            raise Exception("Failed to create user - no data returned")
            
    except Exception as e:
        logger.error(f"Error creating user {user_profile['email']}: {str(e)}")
        raise

def create_user_features(user_id: str, features: Dict[str, Any]) -> None:
    """
    Create user features in the database
    
    Args:
        user_id: User UUID
        features: User features data
    """
    try:
        supabase = get_supabase_client()
        
        features_data = {
            'user_id': user_id,
            **features
        }
        
        # Insert user features
        response = supabase.client.table('user_features').insert(features_data).execute()
        
        if not response.data:
            raise Exception("Failed to create user features - no data returned")
            
        logger.debug(f"Created features for user ID: {user_id}")
        
    except Exception as e:
        logger.error(f"Error creating features for user {user_id}: {str(e)}")
        raise

def seed_users() -> None:
    """
    Main function to seed the database with sample users
    """
    try:
        logger.info("Starting database seeding process...")
        
        # Check if seeding is needed
        existing_user_count = check_existing_users()
        
        if existing_user_count > MIN_EXISTING_USERS:
            logger.info(f"Database already has {existing_user_count} users (> {MIN_EXISTING_USERS}). Skipping seeding to prevent accidental re-seeding.")
            print(f"✅ Database already populated with {existing_user_count} users. Seeding skipped.")
            return
        
        logger.info(f"Proceeding with seeding {NUM_USERS_TO_SEED} users...")
        
        created_users = []
        
        # Generate and create users
        for i in range(NUM_USERS_TO_SEED):
            try:
                # Generate user profile and features
                user_profile = generate_user_profile()
                user_features = generate_user_features()
                
                # Create user in database
                user_id = create_user_in_database(user_profile)
                
                # Create user features
                create_user_features(user_id, user_features)
                
                created_users.append({
                    'id': user_id,
                    'email': user_profile['email'],
                    'name': user_profile['name']
                })
                
                # Progress indicator
                if (i + 1) % 10 == 0:
                    logger.info(f"Created {i + 1}/{NUM_USERS_TO_SEED} users...")
                    
            except Exception as e:
                logger.error(f"Failed to create user {i + 1}: {str(e)}")
                # Continue with next user instead of failing completely
                continue
        
        logger.info(f"Successfully created {len(created_users)} users with features")
        
        # Print summary
        print(f"\n✅ Database seeding completed successfully!")
        print(f"📊 Created {len(created_users)} sample employees")
        print(f"📧 Each user has realistic OCEAN personality scores and email behavior data")
        print(f"\n🔄 Next step: Run 'python api/cron_job.py' to calculate initial risk scores")
        
        # Show sample of created users
        if created_users:
            print(f"\n📋 Sample of created users:")
            for user in created_users[:5]:  # Show first 5 users
                print(f"   • {user['name']} ({user['email']})")
            if len(created_users) > 5:
                print(f"   ... and {len(created_users) - 5} more")
        
    except Exception as e:
        logger.error(f"Database seeding failed: {str(e)}")
        print(f"❌ Database seeding failed: {str(e)}")
        sys.exit(1)

def main():
    """Main entry point"""
    try:
        # Validate configuration
        settings = get_settings()
        if not settings.validate():
            print("❌ Configuration validation failed. Please check your environment variables.")
            sys.exit(1)
        
        # Test database connection
        supabase = get_supabase_client()
        if not supabase.health_check():
            print("❌ Database connection failed. Please check your Supabase configuration.")
            sys.exit(1)
        
        print("🌱 Insider Threat Dashboard - Database Seeding")
        print("=" * 50)
        
        # Run seeding
        seed_users()
        
    except KeyboardInterrupt:
        print("\n⚠️  Seeding interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        print(f"❌ Unexpected error: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()