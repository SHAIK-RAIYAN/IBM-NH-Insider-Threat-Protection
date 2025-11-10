#!/usr/bin/env python3
"""
Update user name for better display in alerts
"""

from supabase_client import get_supabase_client

def update_user_name():
    """Update user name"""
    try:
        supabase_client = get_supabase_client()
        
        print("✏️ Updating User Name")
        print("=" * 30)
        
        user_email = "user_user_34fU4mWoPNHfMEQyKm8jRdvxffa@example.com"
        new_name = "SHAIK RAIYAN"
        
        # Update the user's name
        response = supabase_client.client.table('users').update({
            'name': new_name
        }).eq('email', user_email).execute()
        
        if response.data:
            print(f"✅ Updated user name to: {new_name}")
            print(f"   Email: {user_email}")
        else:
            print(f"❌ Failed to update user name")
        
    except Exception as e:
        print(f"❌ Error: {str(e)}")

if __name__ == "__main__":
    update_user_name()