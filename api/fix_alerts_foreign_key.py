#!/usr/bin/env python3
"""
Fix the foreign key relationship between alerts and users tables
"""

from supabase_client import get_supabase_client

def fix_foreign_key():
    """Fix the foreign key relationship"""
    try:
        supabase_client = get_supabase_client()
        
        print("🔧 Fixing Alerts Foreign Key Relationship")
        print("=" * 50)
        
        # Test the query without foreign key first
        print("1. Testing alerts query without foreign key...")
        response = supabase_client.client.table('alerts').select('id, user_id, title').limit(2).execute()
        
        if response.data:
            print(f"   ✅ Found {len(response.data)} alerts")
            for alert in response.data:
                print(f"      - {alert['title']} (User: {alert['user_id']})")
        else:
            print("   ❌ No alerts found")
            return
        
        # Test users query
        print("\n2. Testing users query...")
        users_response = supabase_client.client.table('users').select('id, email, name').limit(2).execute()
        
        if users_response.data:
            print(f"   ✅ Found {len(users_response.data)} users")
            for user in users_response.data:
                print(f"      - {user['name']} ({user['email']})")
        else:
            print("   ❌ No users found")
            return
        
        # Test the join query with a different approach
        print("\n3. Testing join query with different syntax...")
        
        # Try without specifying the foreign key name
        try:
            join_response = supabase_client.client.table('alerts').select(
                """
                id, user_id, title, 
                users(email, name)
                """
            ).limit(2).execute()
            
            if join_response.data:
                print(f"   ✅ Join query works! Found {len(join_response.data)} alerts with user data")
                for alert in join_response.data:
                    print(f"      - {alert['title']}")
                    print(f"        User data: {alert.get('users')}")
            else:
                print("   ❌ Join query returned no data")
                
        except Exception as join_error:
            print(f"   ❌ Join query failed: {str(join_error)}")
            
            # Try manual join approach
            print("\n4. Using manual join approach...")
            
            # Get alerts
            alerts_response = supabase_client.client.table('alerts').select('*').limit(3).execute()
            
            if alerts_response.data:
                print(f"   ✅ Got {len(alerts_response.data)} alerts, fetching user data manually...")
                
                for alert in alerts_response.data:
                    user_response = supabase_client.client.table('users').select('email, name').eq('id', alert['user_id']).execute()
                    
                    if user_response.data:
                        user = user_response.data[0]
                        print(f"      - {alert['title']}")
                        print(f"        User: {user['name']} ({user['email']})")
                    else:
                        print(f"      - {alert['title']}")
                        print(f"        User: Not found for ID {alert['user_id']}")
        
        print(f"\n📝 Recommendation:")
        print(f"   The foreign key relationship might not exist in Supabase.")
        print(f"   We should use manual joins or fix the relationship in Supabase dashboard.")
        
    except Exception as e:
        print(f"❌ Error: {str(e)}")

if __name__ == "__main__":
    fix_foreign_key()