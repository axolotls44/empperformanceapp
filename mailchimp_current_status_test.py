#!/usr/bin/env python3
"""
Current Mailchimp Status Test - Check if issue is resolved
"""

import requests
import json
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv('/app/frontend/.env')
BASE_URL = os.getenv('REACT_APP_BACKEND_URL', 'https://teamtask-central-2.preview.emergentagent.com')
API_BASE = f"{BASE_URL}/api"

def test_current_mailchimp_status():
    """Test current Mailchimp email service status"""
    
    # Login as admin
    session = requests.Session()
    login_response = session.post(f"{API_BASE}/auth/login", json={
        "username": "admin",
        "password": "admin123"
    })
    
    if login_response.status_code != 200:
        print(f"❌ Login failed: {login_response.status_code}")
        return False
    
    token = login_response.json()['access_token']
    headers = {"Authorization": f"Bearer {token}"}
    
    print("🔍 CURRENT MAILCHIMP STATUS CHECK")
    print("=" * 50)
    
    # 1. Check email service settings
    settings_response = session.get(f"{API_BASE}/settings/email-service", headers=headers)
    
    if settings_response.status_code == 200:
        settings = settings_response.json()
        print(f"✅ Current Provider: {settings.get('current_provider')}")
        print(f"✅ Mailchimp Configured: {settings.get('mailchimp_configured')}")
        print(f"✅ Mailchimp Connection: {settings.get('mailchimp_connection_status')}")
    else:
        print(f"❌ Failed to get settings: {settings_response.status_code}")
        return False
    
    # 2. Test email service
    test_response = session.post(f"{API_BASE}/settings/email-service/test", headers=headers)
    
    if test_response.status_code == 200:
        test_result = test_response.json()
        print(f"📧 Email Test Success: {test_result.get('success')}")
        print(f"📧 Email Test Message: {test_result.get('message')}")
        print(f"📧 Email Test Provider: {test_result.get('provider')}")
        
        if test_result.get('success'):
            print("✅ MAILCHIMP EMAIL SERVICE IS WORKING!")
            return True
        else:
            print("❌ MAILCHIMP EMAIL SERVICE STILL FAILING")
            return False
    else:
        print(f"❌ Failed to test email: {test_response.status_code}")
        return False

if __name__ == "__main__":
    test_current_mailchimp_status()