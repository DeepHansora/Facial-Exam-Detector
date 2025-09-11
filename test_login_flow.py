#!/usr/bin/env python3
"""
Test Login Flow - Verify authentication and routing works
"""

import requests
import sys

def test_login_flow():
    """Test the complete login flow"""
    base_url = "http://127.0.0.1:5000"
    
    print("🧪 Testing Login Flow...")
    print("=" * 40)
    
    try:
        # Test 1: Check main page
        print("1. Testing main page...")
        response = requests.get(base_url)
        if response.status_code == 200:
            print("✅ Main page loads successfully")
        else:
            print(f"❌ Main page failed: {response.status_code}")
            return False
        
        # Test 2: Check if we can access the login page
        print("\n2. Testing login page access...")
        response = requests.get(f"{base_url}/")
        if "exam portal" in response.text.lower() or "login" in response.text.lower():
            print("✅ Login page contains expected content")
        else:
            print("❌ Login page missing expected content")
        
        # Test 3: Test login with existing user
        print("\n3. Testing login with test user...")
        session = requests.Session()
        
        # First, get the main page to establish session
        session.get(base_url)
        
        # Attempt login
        login_data = {
            'email': 'test@example.com',
            'password': 'password123'
        }
        
        response = session.post(f"{base_url}/login", data=login_data, allow_redirects=False)
        
        if response.status_code in [302, 303]:  # Redirect means login worked
            print("✅ Login successful - redirecting as expected")
            
            # Follow the redirect
            if 'Location' in response.headers:
                redirect_url = response.headers['Location']
                print(f"   → Redirecting to: {redirect_url}")
                
                # Follow redirect
                dashboard_response = session.get(redirect_url if redirect_url.startswith('http') else base_url + redirect_url)
                
                if dashboard_response.status_code == 200:
                    print("✅ Dashboard loads successfully after login")
                    
                    # Check if dashboard content is present
                    content = dashboard_response.text.lower()
                    if "dashboard" in content or "welcome" in content:
                        print("✅ Dashboard contains expected content")
                    else:
                        print("❌ Dashboard missing expected content")
                        print(f"Content preview: {content[:200]}...")
                        
                else:
                    print(f"❌ Dashboard failed to load: {dashboard_response.status_code}")
                    return False
            else:
                print("❌ No redirect location in response")
                return False
        else:
            print(f"❌ Login failed: {response.status_code}")
            print(f"Response: {response.text[:200]}...")
            return False
        
        print("\n🎉 All login flow tests passed!")
        return True
        
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to server. Make sure to run 'python app.py' first!")
        return False
    except Exception as e:
        print(f"❌ Test error: {e}")
        return False

if __name__ == "__main__":
    success = test_login_flow()
    sys.exit(0 if success else 1)
