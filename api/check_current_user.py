#!/usr/bin/env python3
"""
Check the current user information
"""

from supabase_client import get_supabase_client

def check_current_user():
    """Check current user information"""
    try:
        supabase_client = get_supabase_client()
        
        print("👤 Checking Current User Information")
        print("=" * 40)
        
        # Look for the user with the email from the alerts
        user_email = "user_user_34fU4mWoPNHfMEQyKm8jRdvxffa@example.com"
        
        user_response = supabase_client.client.table('users').select('*').eq('email', user_email).execute()
        
        if user_response.data:
            user = user_response.data[0]
            print(f"✅ Found user:")
            print(f"   ID: {user['id']}")
            print(f"   Email: {user['email']}")
            print(f"   Name: {user.get('name', 'NOT SET')}")
            print(f"   Role: {user.get('role', 'NOT SET')}")
            print(f"   Clerk ID: {user.get('clerk_id', 'NOT SET')}")
            
            # Check if this user has a risk score
            risk_response = supabase_client.client.table('risk_scores').select('*').eq('user_id', user['id']).execute()
            
            if risk_response.data:
                risk = risk_response.data[0]
                print(f"\n📊 Risk Score:")
                print(f"   Score: {risk['score']}")
                print(f"   Factors: {risk.get('top_risk_factors', [])}")
            else:
                print(f"\n❌ No risk score found for this user")
                
        else:
            print(f"❌ User not found: {user_email}")
            
            # Check for shaikraiyan2005@gmail.com instead
            print(f"\n🔍 Checking for shaikraiyan2005@gmail.com...")
            user_response2 = supabase_client.client.table('users').select('*').eq('email', 'shaikraiyan2005@gmail.com').execute()
            
            if user_response2.data:
                user = user_response2.data[0]
                print(f"✅ Found user:")
                print(f"   ID: {user['id']}")
                print(f"   Email: {user['email']}")
                print(f"   Name: {user.get('name', 'NOT SET')}")
                print(f"   Role: {user.get('role', 'NOT SET')}")
                print(f"   Clerk ID: {user.get('clerk_id', 'NOT SET')}")
                
                # Check risk score
                risk_response = supabase_client.client.table('risk_scores').select('*').eq('user_id', user['id']).execute()
                
                if risk_response.data:
                    risk = risk_response.data[0]
                    print(f"\n📊 Risk Score:")
                    print(f"   Score: {risk['score']}")
                    print(f"   Factors: {risk.get('top_risk_factors', [])}")
                else:
                    print(f"\n❌ No risk score found for this user")
            else:
                print(f"❌ User not found: shaikraiyan2005@gmail.com")
        
    except Exception as e:
        print(f"❌ Error: {str(e)}")

if __name__ == "__main__":
    check_current_user()