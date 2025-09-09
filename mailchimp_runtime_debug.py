#!/usr/bin/env python3
"""
Debug Mailchimp runtime configuration vs .env file
"""

import requests
import json
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv('/app/frontend/.env')
BASE_URL = os.getenv('REACT_APP_BACKEND_URL', 'https://teamtask-central-2.preview.emergentagent.com')
API_BASE = f"{BASE_URL}/api"

def debug_mailchimp_runtime():
    """Debug Mailchimp runtime vs .env configuration"""
    
    print("🔍 MAILCHIMP RUNTIME vs .ENV DEBUG")
    print("=" * 60)
    
    # 1. Check .env file
    print("\n📁 BACKEND .ENV FILE:")
    env_file_path = '/app/backend/.env'
    
    if os.path.exists(env_file_path):
        with open(env_file_path, 'r') as f:
            env_content = f.read()
        
        for line in env_content.split('\n'):
            line = line.strip()
            if 'MAILCHIMP' in line or 'EMAIL_SERVICE' in line:
                print(f"   {line}")
    
    # 2. Login and check runtime settings
    session = requests.Session()
    login_response = session.post(f"{API_BASE}/auth/login", json={
        "username": "admin",
        "password": "admin123"
    })
    
    if login_response.status_code != 200:
        print(f"❌ Login failed: {login_response.status_code}")
        return
    
    token = login_response.json()['access_token']
    headers = {"Authorization": f"Bearer {token}"}
    
    # 3. Check runtime settings
    print("\n⚙️ RUNTIME SETTINGS:")
    settings_response = session.get(f"{API_BASE}/settings/email-service", headers=headers)
    
    if settings_response.status_code == 200:
        settings = settings_response.json()
        for key, value in settings.items():
            print(f"   {key}: {value}")
    
    # 4. Try to update Mailchimp settings to see what happens
    print("\n🧪 TESTING MAILCHIMP CONFIGURATION UPDATE:")
    
    update_data = {
        "provider": "mailchimp",
        "mailchimp_api_key": "test-key-12345",
        "mailchimp_from_email": "test@example.com",
        "mailchimp_from_name": "Test TaskFlow"
    }
    
    update_response = session.post(f"{API_BASE}/settings/email-service", 
                                 json=update_data, headers=headers)
    
    if update_response.status_code == 200:
        print("✅ Settings update accepted")
        updated_settings = update_response.json()
        print(f"   Updated Provider: {updated_settings.get('current_provider')}")
        print(f"   Updated Mailchimp Configured: {updated_settings.get('mailchimp_configured')}")
    else:
        print(f"❌ Settings update failed: {update_response.status_code}")
        print(f"   Response: {update_response.text}")
    
    # 5. Test email after update
    print("\n📧 TESTING EMAIL AFTER UPDATE:")
    test_response = session.post(f"{API_BASE}/settings/email-service/test", headers=headers)
    
    if test_response.status_code == 200:
        test_result = test_response.json()
        print(f"   Success: {test_result.get('success')}")
        print(f"   Message: {test_result.get('message')}")
        print(f"   Provider: {test_result.get('provider')}")
    else:
        print(f"❌ Email test failed: {test_response.status_code}")

if __name__ == "__main__":
    debug_mailchimp_runtime()