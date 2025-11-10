#!/usr/bin/env python3
"""
Create risk score for a specific user
"""

import asyncio
from supabase_client import get_supabase_client
from utils import get_current_timestamp

async def create_risk_score_for_user(user_email: str):
    """Create a risk score record for a specific user"""
    try:
        supabase_client = get_supabase_client()
        
        # Find the user by email
        user_response = supabase_client.client.table('users').select('*').eq('email', user_email).execute()
        
        if not user_response.data:
            print(f"❌ User not found: {user_email}")
            return False
        
        user = user_response.data[0]
        user_id = user['id']
        
        print(f"👤 Found user: {user['name']} ({user_email})")
        
        # Check if risk score already exists
        risk_response = supabase_client.client.table('risk_scores').select('*').eq('user_id', user_id).execute()
        
        if risk_response.data:
            current_score = risk_response.data[0]['score']
            print(f"✅ Risk score already exists: {current_score}")
            return True
        
        # Create new risk score record
        risk_data = {
            'user_id': user_id,
            'score': 15.0,  # Starting score
            'top_risk_factors': ['New user account'],
            'recommendations': [
                'Complete security training',
                'Set up two-factor authentication',
                'Review data access policies'
            ],
            'last_updated': get_current_timestamp().isoformat()
        }
        
        create_response = supabase_client.client.table('risk_scores').insert(risk_data).execute()
        
        if create_response.data:
            print(f"✅ Created risk score for {user_email}: 15.0")
            return True
        else:
            print(f"❌ Failed to create risk score for {user_email}")
            return False
            
    except Exception as e:
        print(f"❌ Error creating risk score: {str(e)}")
        return False

async def main():
    """Main function"""
    print("🔧 Creating Risk Score for User")
    print("=" * 40)
    
    # Get user email from input or use default
    user_email = "user_user_34fU4mWoPNHfMEQyKm8jRdvxffa@example.com"  # Current user
    
    success = await create_risk_score_for_user(user_email)
    
    if success:
        print(f"\n🎉 Risk score created successfully for {user_email}")
        print("   Now visit /db-admin to increase the risk score!")
    else:
        print(f"\n❌ Failed to create risk score for {user_email}")

if __name__ == "__main__":
    asyncio.run(main())