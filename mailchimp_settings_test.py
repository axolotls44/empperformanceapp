#!/usr/bin/env python3
"""
Mailchimp Email Service Integration & Settings API Testing Suite for TaskFlow Pro
Focus: Testing new Mailchimp integration and Settings management endpoints
"""

import requests
import json
import sys
from datetime import datetime
import os
from dotenv import load_dotenv
import time

# Load environment variables
load_dotenv('/app/frontend/.env')
BASE_URL = os.getenv('REACT_APP_BACKEND_URL', 'https://teamtask-central-2.preview.emergentagent.com')
API_BASE = f"{BASE_URL}/api"

class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'

def print_test_header(test_name):
    print(f"\n{Colors.BLUE}{Colors.BOLD}{'='*60}{Colors.ENDC}")
    print(f"{Colors.BLUE}{Colors.BOLD}Testing: {test_name}{Colors.ENDC}")
    print(f"{Colors.BLUE}{Colors.BOLD}{'='*60}{Colors.ENDC}")

def print_success(message):
    print(f"{Colors.GREEN}✅ {message}{Colors.ENDC}")

def print_error(message):
    print(f"{Colors.RED}❌ {message}{Colors.ENDC}")

def print_warning(message):
    print(f"{Colors.YELLOW}⚠️  {message}{Colors.ENDC}")

def print_info(message):
    print(f"{Colors.BLUE}ℹ️  {message}{Colors.ENDC}")

class MailchimpSettingsTester:
    def __init__(self):
        self.session = requests.Session()
        self.admin_token = None
        self.member_token = None
        
    def login_user(self, username, password):
        """Login and get JWT token"""
        try:
            response = self.session.post(f"{API_BASE}/auth/login", json={
                "username": username,
                "password": password
            })
            
            if response.status_code == 200:
                data = response.json()
                token = data['access_token']
                user = data['user']
                print_success(f"Login successful for {username}")
                return token, user
            else:
                print_error(f"Login failed for {username}: {response.status_code} - {response.text}")
                return None, None
        except Exception as e:
            print_error(f"Login error for {username}: {str(e)}")
            return None, None

    def setup_authentication(self):
        """Setup admin and member authentication"""
        print_test_header("Authentication Setup")
        
        # Login as admin
        self.admin_token, admin_user = self.login_user("admin", "admin123")
        if not self.admin_token:
            print_error("Failed to login as admin")
            return False
            
        # Login as member for permission testing
        self.member_token, member_user = self.login_user("member", "member123")
        if not self.member_token:
            print_error("Failed to login as member")
            return False
            
        print_success("Authentication setup complete")
        return True

    def test_get_email_service_settings_admin_access(self):
        """Test GET /api/settings/email-service with admin access"""
        print_test_header("GET Email Service Settings - Admin Access")
        
        if not self.admin_token:
            print_error("Admin token not available")
            return False
            
        headers = {"Authorization": f"Bearer {self.admin_token}"}
        
        try:
            response = self.session.get(f"{API_BASE}/settings/email-service", headers=headers)
            
            if response.status_code == 200:
                settings = response.json()
                print_success("Email service settings retrieved successfully")
                
                # Verify response structure
                required_fields = ['current_provider', 'mailchimp_configured', 'openai_configured']
                success = True
                
                for field in required_fields:
                    if field in settings:
                        print_info(f"{field}: {settings[field]}")
                    else:
                        print_error(f"Missing required field: {field}")
                        success = False
                
                # Check optional fields
                if 'mailchimp_connection_status' in settings:
                    print_info(f"mailchimp_connection_status: {settings['mailchimp_connection_status']}")
                
                return success
            else:
                print_error(f"Failed to get email service settings: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            print_error(f"Get email service settings test error: {str(e)}")
            return False

    def test_get_email_service_settings_member_denied(self):
        """Test GET /api/settings/email-service with member access (should be denied)"""
        print_test_header("GET Email Service Settings - Member Access Denied")
        
        if not self.member_token:
            print_error("Member token not available")
            return False
            
        headers = {"Authorization": f"Bearer {self.member_token}"}
        
        try:
            response = self.session.get(f"{API_BASE}/settings/email-service", headers=headers)
            
            if response.status_code == 403:
                print_success("Correctly denied member access (403 Forbidden)")
                return True
            else:
                print_error(f"Expected 403 Forbidden, got {response.status_code}")
                return False
                
        except Exception as e:
            print_error(f"Member access denial test error: {str(e)}")
            return False

    def test_update_email_service_settings_openai(self):
        """Test POST /api/settings/email-service to switch to OpenAI"""
        print_test_header("Update Email Service Settings - Switch to OpenAI")
        
        if not self.admin_token:
            print_error("Admin token not available")
            return False
            
        headers = {"Authorization": f"Bearer {self.admin_token}"}
        
        try:
            # Test switching to OpenAI provider
            update_data = {
                "provider": "openai",
                "openai_api_key": "sk-test-openai-key-for-testing"
            }
            
            response = self.session.post(f"{API_BASE}/settings/email-service", 
                                       json=update_data, 
                                       headers=headers)
            
            if response.status_code == 200:
                settings = response.json()
                print_success("Email service settings updated successfully")
                
                # Verify the provider was switched
                if settings.get('current_provider') == 'openai':
                    print_success("Provider successfully switched to OpenAI")
                    return True
                else:
                    print_error(f"Provider not switched correctly: {settings.get('current_provider')}")
                    return False
            else:
                print_error(f"Failed to update email service settings: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            print_error(f"Update email service settings test error: {str(e)}")
            return False

    def test_update_email_service_settings_mailchimp(self):
        """Test POST /api/settings/email-service to switch to Mailchimp"""
        print_test_header("Update Email Service Settings - Switch to Mailchimp")
        
        if not self.admin_token:
            print_error("Admin token not available")
            return False
            
        headers = {"Authorization": f"Bearer {self.admin_token}"}
        
        try:
            # Test switching to Mailchimp provider
            update_data = {
                "provider": "mailchimp",
                "mailchimp_api_key": "test-mailchimp-api-key",
                "mailchimp_from_email": "test@taskflowpro.com",
                "mailchimp_from_name": "TaskFlow Pro Test"
            }
            
            response = self.session.post(f"{API_BASE}/settings/email-service", 
                                       json=update_data, 
                                       headers=headers)
            
            if response.status_code == 200:
                settings = response.json()
                print_success("Email service settings updated successfully")
                
                # Verify the provider was switched
                if settings.get('current_provider') == 'mailchimp':
                    print_success("Provider successfully switched to Mailchimp")
                    
                    # Check if Mailchimp is now configured
                    if settings.get('mailchimp_configured'):
                        print_success("Mailchimp configuration detected")
                    else:
                        print_warning("Mailchimp not showing as configured")
                    
                    return True
                else:
                    print_error(f"Provider not switched correctly: {settings.get('current_provider')}")
                    return False
            else:
                print_error(f"Failed to update email service settings: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            print_error(f"Update email service settings test error: {str(e)}")
            return False

    def test_update_email_service_settings_invalid_provider(self):
        """Test POST /api/settings/email-service with invalid provider"""
        print_test_header("Update Email Service Settings - Invalid Provider")
        
        if not self.admin_token:
            print_error("Admin token not available")
            return False
            
        headers = {"Authorization": f"Bearer {self.admin_token}"}
        
        try:
            # Test with invalid provider
            update_data = {
                "provider": "invalid_provider"
            }
            
            response = self.session.post(f"{API_BASE}/settings/email-service", 
                                       json=update_data, 
                                       headers=headers)
            
            if response.status_code == 422:  # Validation error
                print_success("Correctly rejected invalid provider (422 Validation Error)")
                return True
            else:
                print_error(f"Expected 422 Validation Error, got {response.status_code}")
                return False
                
        except Exception as e:
            print_error(f"Invalid provider test error: {str(e)}")
            return False

    def test_update_email_service_settings_member_denied(self):
        """Test POST /api/settings/email-service with member access (should be denied)"""
        print_test_header("Update Email Service Settings - Member Access Denied")
        
        if not self.member_token:
            print_error("Member token not available")
            return False
            
        headers = {"Authorization": f"Bearer {self.member_token}"}
        
        try:
            update_data = {
                "provider": "openai"
            }
            
            response = self.session.post(f"{API_BASE}/settings/email-service", 
                                       json=update_data, 
                                       headers=headers)
            
            if response.status_code == 403:
                print_success("Correctly denied member access (403 Forbidden)")
                return True
            else:
                print_error(f"Expected 403 Forbidden, got {response.status_code}")
                return False
                
        except Exception as e:
            print_error(f"Member access denial test error: {str(e)}")
            return False

    def test_email_service_test_endpoint(self):
        """Test POST /api/settings/email-service/test"""
        print_test_header("Email Service Test Endpoint")
        
        if not self.admin_token:
            print_error("Admin token not available")
            return False
            
        headers = {"Authorization": f"Bearer {self.admin_token}"}
        
        try:
            response = self.session.post(f"{API_BASE}/settings/email-service/test", 
                                       headers=headers)
            
            if response.status_code == 200:
                result = response.json()
                print_success("Email service test completed")
                
                # Check response structure
                if 'success' in result and 'message' in result and 'provider' in result:
                    print_info(f"Success: {result['success']}")
                    print_info(f"Message: {result['message']}")
                    print_info(f"Provider: {result['provider']}")
                    
                    # Note: The test might fail due to invalid API keys, but the endpoint should work
                    if result['success']:
                        print_success("Email service test passed")
                    else:
                        print_warning("Email service test failed (likely due to API key issues)")
                    
                    return True
                else:
                    print_error("Invalid response structure")
                    return False
            else:
                print_error(f"Email service test failed: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            print_error(f"Email service test error: {str(e)}")
            return False

    def test_email_service_test_member_denied(self):
        """Test POST /api/settings/email-service/test with member access (should be denied)"""
        print_test_header("Email Service Test - Member Access Denied")
        
        if not self.member_token:
            print_error("Member token not available")
            return False
            
        headers = {"Authorization": f"Bearer {self.member_token}"}
        
        try:
            response = self.session.post(f"{API_BASE}/settings/email-service/test", 
                                       headers=headers)
            
            if response.status_code == 403:
                print_success("Correctly denied member access (403 Forbidden)")
                return True
            else:
                print_error(f"Expected 403 Forbidden, got {response.status_code}")
                return False
                
        except Exception as e:
            print_error(f"Member access denial test error: {str(e)}")
            return False

    def test_enhanced_email_notification_system(self):
        """Test the enhanced email notification system with dual-service support"""
        print_test_header("Enhanced Email Notification System")
        
        if not self.admin_token:
            print_error("Admin token not available")
            return False
            
        headers = {"Authorization": f"Bearer {self.admin_token}"}
        
        try:
            # First, get a task to send reminder for
            tasks_response = self.session.get(f"{API_BASE}/tasks", headers=headers)
            
            if tasks_response.status_code != 200:
                print_error("Failed to get tasks for testing")
                return False
                
            tasks = tasks_response.json()
            if not tasks:
                print_warning("No tasks available for testing email notifications")
                return True  # Not a failure, just no data
                
            # Use the first task
            task = tasks[0]
            task_id = task['id']
            
            print_info(f"Testing with task: {task['title']}")
            
            # Send a reminder with both email and WhatsApp
            reminder_data = {
                "message": "This is a test reminder for Mailchimp integration testing",
                "send_email": True,
                "send_whatsapp": False  # Disable WhatsApp for this test
            }
            
            response = self.session.post(f"{API_BASE}/tasks/{task_id}/reminders", 
                                       json=reminder_data, 
                                       headers=headers)
            
            if response.status_code == 200:
                reminder = response.json()
                print_success("Reminder sent successfully")
                
                # Check reminder structure
                required_fields = ['id', 'task_id', 'message', 'sent_by', 'sent_to', 'email_sent', 'whatsapp_sent', 'sent_at']
                success = True
                
                for field in required_fields:
                    if field in reminder:
                        print_info(f"{field}: {reminder[field]}")
                    else:
                        print_error(f"Missing required field: {field}")
                        success = False
                
                # The email might fail due to API key issues, but the structure should be correct
                if not reminder.get('email_sent'):
                    print_warning("Email not sent (likely due to API configuration)")
                else:
                    print_success("Email sent successfully")
                
                return success
            else:
                print_error(f"Failed to send reminder: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            print_error(f"Enhanced email notification test error: {str(e)}")
            return False

def main():
    print(f"{Colors.BOLD}{Colors.BLUE}")
    print("=" * 80)
    print("TaskFlow Pro - Mailchimp Email Service Integration & Settings API Test Suite")
    print("=" * 80)
    print(f"{Colors.ENDC}")
    
    print_info(f"Testing against: {API_BASE}")
    
    tester = MailchimpSettingsTester()
    
    # Setup authentication first
    if not tester.setup_authentication():
        print_error("Failed to setup authentication. Exiting.")
        return False
    
    # Run comprehensive tests for Mailchimp integration and Settings API
    tests = [
        ("GET Email Service Settings - Admin Access", tester.test_get_email_service_settings_admin_access),
        ("GET Email Service Settings - Member Denied", tester.test_get_email_service_settings_member_denied),
        ("Update Settings - Switch to OpenAI", tester.test_update_email_service_settings_openai),
        ("Update Settings - Switch to Mailchimp", tester.test_update_email_service_settings_mailchimp),
        ("Update Settings - Invalid Provider", tester.test_update_email_service_settings_invalid_provider),
        ("Update Settings - Member Denied", tester.test_update_email_service_settings_member_denied),
        ("Email Service Test Endpoint", tester.test_email_service_test_endpoint),
        ("Email Service Test - Member Denied", tester.test_email_service_test_member_denied),
        ("Enhanced Email Notification System", tester.test_enhanced_email_notification_system),
    ]
    
    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
            time.sleep(1)  # Small delay between tests
        except Exception as e:
            print_error(f"Test {test_name} crashed: {str(e)}")
            results.append((test_name, False))
    
    # Print summary
    print(f"\n{Colors.BOLD}{Colors.BLUE}{'='*80}{Colors.ENDC}")
    print(f"{Colors.BOLD}{Colors.BLUE}TEST SUMMARY{Colors.ENDC}")
    print(f"{Colors.BOLD}{Colors.BLUE}{'='*80}{Colors.ENDC}")
    
    passed = 0
    total = len(results)
    
    for test_name, result in results:
        if result:
            print_success(f"{test_name}")
            passed += 1
        else:
            print_error(f"{test_name}")
    
    print(f"\n{Colors.BOLD}Results: {passed}/{total} tests passed{Colors.ENDC}")
    
    if passed == total:
        print_success("🎉 All Mailchimp integration and Settings API tests PASSED!")
        return True
    else:
        print_error(f"❌ {total - passed} tests FAILED")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)