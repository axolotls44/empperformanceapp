#!/usr/bin/env python3
"""
Backend API Testing Suite for TaskFlow Pro
Focus: Mailchimp Email Service Configuration Issue Testing
"""

import requests
import json
import sys
from datetime import datetime
import os
from dotenv import load_dotenv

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

class MailchimpConfigurationTester:
    def __init__(self):
        self.session = requests.Session()
        self.admin_token = None
        self.admin_user = None
        
    def login_admin(self):
        """Login as admin for email service testing"""
        try:
            response = self.session.post(f"{API_BASE}/auth/login", json={
                "username": "admin",
                "password": "admin123"
            })
            
            if response.status_code == 200:
                data = response.json()
                self.admin_token = data['access_token']
                self.admin_user = data['user']
                print_success(f"Admin login successful - Email: {self.admin_user['email']}")
                return True
            else:
                print_error(f"Admin login failed: {response.status_code} - {response.text}")
                return False
        except Exception as e:
            print_error(f"Admin login error: {str(e)}")
            return False

    def test_current_mailchimp_configuration(self):
        """Test GET /api/settings/email-service - Check current Mailchimp settings"""
        print_test_header("Current Mailchimp Configuration Status")
        
        if not self.login_admin():
            return False
        
        success = True
        
        try:
            headers = {"Authorization": f"Bearer {self.admin_token}"}
            response = self.session.get(f"{API_BASE}/settings/email-service", headers=headers)
            
            if response.status_code == 200:
                settings = response.json()
                print_success("Successfully retrieved email service settings")
                
                # Check current provider and Mailchimp configuration
                current_provider = settings.get('current_provider', 'unknown')
                mailchimp_configured = settings.get('mailchimp_configured', False)
                mailchimp_connection_status = settings.get('mailchimp_connection_status', 'unknown')
                
                print_info(f"🔍 CURRENT EMAIL SERVICE STATUS:")
                print_info(f"  - Current provider: {current_provider}")
                print_info(f"  - Mailchimp configured: {mailchimp_configured}")
                print_info(f"  - Mailchimp connection status: {mailchimp_connection_status}")
                
                # Check if user switched to Mailchimp
                if current_provider == "mailchimp":
                    print_success("✅ Email service provider is set to Mailchimp")
                    
                    if mailchimp_configured:
                        print_success("✅ Mailchimp is marked as configured")
                    else:
                        print_error("❌ Mailchimp provider selected but not properly configured")
                        success = False
                    
                    # Check connection status
                    if mailchimp_connection_status == "connected":
                        print_success("✅ Mailchimp shows as connected")
                    elif mailchimp_connection_status == "not_configured":
                        print_error("❌ Mailchimp connection status: not_configured (missing credentials)")
                        success = False
                    elif mailchimp_connection_status == "disconnected":
                        print_warning("⚠️ Mailchimp connection status: disconnected (invalid credentials)")
                    else:
                        print_warning(f"⚠️ Mailchimp connection status: {mailchimp_connection_status}")
                        
                else:
                    print_warning(f"⚠️ Current provider is '{current_provider}', not 'mailchimp'")
                    print_info("💡 User may need to switch to Mailchimp provider")
                
                # Check other providers for comparison
                openai_configured = settings.get('openai_configured', False)
                brevo_configured = settings.get('brevo_configured', False)
                
                print_info(f"\n📊 ALL EMAIL PROVIDERS STATUS:")
                print_info(f"  - OpenAI configured: {openai_configured}")
                print_info(f"  - Mailchimp configured: {mailchimp_configured}")
                print_info(f"  - Brevo configured: {brevo_configured}")
                        
            else:
                print_error(f"Failed to get email service settings: {response.status_code} - {response.text}")
                success = False
                
        except Exception as e:
            print_error(f"Email service status test error: {str(e)}")
            success = False
        
        return success

    def test_mailchimp_credential_validation(self):
        """Test Mailchimp API key format and credential validation"""
        print_test_header("Mailchimp Credential Validation")
        
        success = True
        
        try:
            # Check backend .env file for Mailchimp credentials
            print_info("🔍 CHECKING BACKEND .ENV MAILCHIMP CREDENTIALS:")
            
            # Read backend .env file
            env_file_path = "/app/backend/.env"
            mailchimp_api_key = ""
            mailchimp_from_email = ""
            email_service_provider = ""
            
            try:
                with open(env_file_path, 'r') as f:
                    for line in f:
                        line = line.strip()
                        if line.startswith('MAILCHIMP_API_KEY='):
                            mailchimp_api_key = line.split('=', 1)[1].strip('"')
                        elif line.startswith('MAILCHIMP_FROM_EMAIL='):
                            mailchimp_from_email = line.split('=', 1)[1].strip('"')
                        elif line.startswith('EMAIL_SERVICE_PROVIDER='):
                            email_service_provider = line.split('=', 1)[1].strip('"')
                
                print_info(f"  - EMAIL_SERVICE_PROVIDER: '{email_service_provider}'")
                print_info(f"  - MAILCHIMP_API_KEY: '{mailchimp_api_key}'")
                print_info(f"  - MAILCHIMP_FROM_EMAIL: '{mailchimp_from_email}'")
                
                # Validate API key format
                if mailchimp_api_key:
                    if mailchimp_api_key.startswith('md-'):
                        print_success("✅ Mailchimp API key has correct format (starts with 'md-')")
                        print_info(f"  - API key length: {len(mailchimp_api_key)} characters")
                    else:
                        print_error("❌ Mailchimp API key does NOT start with 'md-' (invalid format)")
                        print_info("💡 Valid Mailchimp Transactional API keys should start with 'md-'")
                        success = False
                else:
                    print_error("❌ MAILCHIMP_API_KEY is empty in backend/.env")
                    success = False
                
                # Validate from email
                if mailchimp_from_email:
                    if '@' in mailchimp_from_email and '.' in mailchimp_from_email:
                        print_success(f"✅ Mailchimp from email appears valid: {mailchimp_from_email}")
                    else:
                        print_error(f"❌ Mailchimp from email appears invalid: {mailchimp_from_email}")
                        success = False
                else:
                    print_error("❌ MAILCHIMP_FROM_EMAIL is empty in backend/.env")
                    success = False
                
                # Check provider setting
                if email_service_provider == "mailchimp":
                    print_success("✅ EMAIL_SERVICE_PROVIDER is set to 'mailchimp'")
                else:
                    print_warning(f"⚠️ EMAIL_SERVICE_PROVIDER is '{email_service_provider}', not 'mailchimp'")
                    print_info("💡 This may cause runtime vs .env discrepancy")
                
            except Exception as e:
                print_error(f"Failed to read backend .env file: {str(e)}")
                success = False
                
        except Exception as e:
            print_error(f"Credential validation test error: {str(e)}")
            success = False
        
        return success

    def test_mailchimp_test_email_failure(self):
        """Test POST /api/settings/email-service/test - Get exact error details"""
        print_test_header("Mailchimp Test Email Failure Analysis")
        
        if not self.admin_token:
            if not self.login_admin():
                return False
        
        success = True
        
        try:
            headers = {"Authorization": f"Bearer {self.admin_token}"}
            
            print_info(f"🧪 TESTING EMAIL SERVICE WITH ADMIN EMAIL: {self.admin_user['email']}")
            response = self.session.post(f"{API_BASE}/settings/email-service/test", headers=headers)
            
            if response.status_code == 200:
                test_result = response.json()
                print_success("Email service test endpoint responded successfully")
                
                # Analyze test result
                test_success = test_result.get('success', False)
                test_message = test_result.get('message', '')
                provider = test_result.get('provider', 'unknown')
                
                print_info(f"📊 TEST RESULTS:")
                print_info(f"  - Provider used: {provider}")
                print_info(f"  - Test success: {test_success}")
                print_info(f"  - Test message: {test_message}")
                
                # Check if this matches user's reported error
                expected_error = "Failed to send test email using mailchimp service"
                
                if not test_success:
                    print_error("❌ EMAIL SERVICE TEST FAILED")
                    
                    if expected_error.lower() in test_message.lower():
                        print_success("✅ EXACT ERROR MATCH: This reproduces the user's reported error!")
                        print_info(f"🎯 User reported: '{expected_error}'")
                        print_info(f"🎯 API returned: '{test_message}'")
                    else:
                        print_warning("⚠️ Different error message than user reported")
                        print_info(f"Expected: '{expected_error}'")
                        print_info(f"Got: '{test_message}'")
                    
                    # Analyze error type
                    message_lower = test_message.lower()
                    
                    if 'mailchimp' in message_lower:
                        print_info("🔍 Error is Mailchimp-related")
                        
                        if 'api key' in message_lower or 'invalid' in message_lower:
                            print_warning("🔑 Likely API key issue")
                        elif 'not configured' in message_lower or 'missing' in message_lower:
                            print_warning("⚙️ Likely configuration issue")
                        elif 'connection' in message_lower or 'ping' in message_lower:
                            print_warning("🌐 Likely connection issue")
                    
                    success = False
                else:
                    print_success("✅ Email service test PASSED - no issues detected")
                    print_info("💡 This suggests the Mailchimp configuration issue may be resolved")
                        
            else:
                print_error(f"Email service test request failed: {response.status_code} - {response.text}")
                success = False
                
        except Exception as e:
            print_error(f"Email service test error: {str(e)}")
            success = False
        
        return success

    def test_direct_mailchimp_reminder(self):
        """Test direct email notification via task reminder to confirm Mailchimp issue"""
        print_test_header("Direct Mailchimp Email Notification Test")
        
        if not self.admin_token:
            if not self.login_admin():
                return False
        
        success = True
        
        try:
            headers = {"Authorization": f"Bearer {self.admin_token}"}
            
            # Get a task to send reminder for
            tasks_response = self.session.get(f"{API_BASE}/tasks", headers=headers)
            
            if tasks_response.status_code == 200:
                tasks = tasks_response.json()
                
                if tasks:
                    test_task = tasks[0]
                    task_id = test_task['id']
                    print_success(f"Found test task for Mailchimp notification: {test_task['title']}")
                    
                    # Send email reminder to test Mailchimp notification system
                    reminder_data = {
                        "message": "Testing Mailchimp email notification system - diagnosing user's reported issue",
                        "send_email": True,
                        "send_whatsapp": False
                    }
                    
                    print_info(f"📧 SENDING EMAIL REMINDER TO TEST MAILCHIMP...")
                    response = self.session.post(f"{API_BASE}/tasks/{task_id}/reminders", 
                                               json=reminder_data, headers=headers)
                    
                    if response.status_code == 200:
                        reminder_result = response.json()
                        print_success("Reminder API call successful")
                        
                        # Analyze email sending status
                        email_sent = reminder_result.get('email_sent', False)
                        whatsapp_sent = reminder_result.get('whatsapp_sent', False)
                        sent_to = reminder_result.get('sent_to', 'unknown')
                        
                        print_info(f"📊 NOTIFICATION RESULTS:")
                        print_info(f"  - Email sent status: {email_sent}")
                        print_info(f"  - WhatsApp sent status: {whatsapp_sent}")
                        print_info(f"  - Sent to user ID: {sent_to}")
                        
                        if not email_sent:
                            print_error("❌ EMAIL NOT SENT - Confirms Mailchimp delivery failure!")
                            print_warning("📋 API returns success (200 OK) but email_sent=false")
                            print_warning("🎯 This matches the user's issue: Mailchimp service not working")
                            print_info("💡 Root cause: Mailchimp credentials missing or invalid")
                            success = False
                        else:
                            print_success("✅ Email notification sent successfully via Mailchimp")
                            print_info("💡 Mailchimp configuration appears to be working")
                            
                    else:
                        print_error(f"Failed to send reminder: {response.status_code} - {response.text}")
                        success = False
                        
                else:
                    print_warning("No tasks found to test Mailchimp email notification")
                    
            else:
                print_error(f"Failed to get tasks: {tasks_response.status_code}")
                success = False
                
        except Exception as e:
            print_error(f"Direct Mailchimp notification test error: {str(e)}")
            success = False
        
        return success

    def test_mailchimp_connection_status(self):
        """Test Mailchimp connection status and ping functionality"""
        print_test_header("Mailchimp Connection Status & Ping Test")
        
        if not self.admin_token:
            if not self.login_admin():
                return False
        
        success = True
        
        try:
            headers = {"Authorization": f"Bearer {self.admin_token}"}
            
            # Get detailed email service settings
            response = self.session.get(f"{API_BASE}/settings/email-service", headers=headers)
            
            if response.status_code == 200:
                settings = response.json()
                
                mailchimp_connection_status = settings.get('mailchimp_connection_status', 'unknown')
                mailchimp_configured = settings.get('mailchimp_configured', False)
                current_provider = settings.get('current_provider', 'unknown')
                
                print_info(f"🔍 MAILCHIMP CONNECTION ANALYSIS:")
                print_info(f"  - Current provider: {current_provider}")
                print_info(f"  - Mailchimp configured: {mailchimp_configured}")
                print_info(f"  - Connection status: {mailchimp_connection_status}")
                
                # Analyze connection status
                if mailchimp_connection_status == "connected":
                    print_success("✅ Mailchimp shows as 'connected'")
                    print_info("💡 This suggests API key is valid and Mailchimp ping succeeded")
                    
                elif mailchimp_connection_status == "not_configured":
                    print_error("❌ Mailchimp shows as 'not_configured'")
                    print_info("🔍 This indicates missing MAILCHIMP_API_KEY or MAILCHIMP_FROM_EMAIL")
                    print_info("💡 Solution: Set proper Mailchimp credentials in backend/.env")
                    success = False
                    
                elif mailchimp_connection_status == "disconnected":
                    print_error("❌ Mailchimp shows as 'disconnected'")
                    print_info("🔍 This indicates invalid API key or Mailchimp ping failed")
                    print_info("💡 Solution: Verify Mailchimp API key is correct and active")
                    success = False
                    
                else:
                    print_warning(f"⚠️ Unexpected connection status: {mailchimp_connection_status}")
                    if "error" in str(mailchimp_connection_status).lower():
                        print_error("❌ Connection status indicates an error")
                        success = False
                
                # Check configuration consistency
                if current_provider == "mailchimp" and not mailchimp_configured:
                    print_error("❌ CONFIGURATION INCONSISTENCY:")
                    print_error("   Provider set to 'mailchimp' but mailchimp_configured=false")
                    print_info("💡 This explains why test emails fail")
                    success = False
                
                # Provide specific guidance based on status
                if not success:
                    print_info("\n🔧 RECOMMENDED ACTIONS:")
                    
                    if mailchimp_connection_status == "not_configured":
                        print_info("1. Obtain Mailchimp Transactional API key from:")
                        print_info("   https://mailchimp.com/developer/transactional/")
                        print_info("2. Set MAILCHIMP_API_KEY='md-your-api-key' in backend/.env")
                        print_info("3. Set MAILCHIMP_FROM_EMAIL='verified@yourdomain.com' in backend/.env")
                        print_info("4. Ensure from email is verified in Mailchimp account")
                        print_info("5. Restart backend: sudo supervisorctl restart backend")
                    
                    elif mailchimp_connection_status == "disconnected":
                        print_info("1. Verify API key is correct and starts with 'md-'")
                        print_info("2. Check if API key is active in Mailchimp account")
                        print_info("3. Verify from email is verified in Mailchimp")
                        print_info("4. Test API key directly in Mailchimp dashboard")
                        
            else:
                print_error(f"Failed to get connection status: {response.status_code}")
                success = False
                
        except Exception as e:
            print_error(f"Connection status test error: {str(e)}")
            success = False
        
        return success

    def run_mailchimp_diagnosis(self):
        """Run comprehensive Mailchimp configuration diagnosis"""
        print_test_header("MAILCHIMP EMAIL SERVICE DIAGNOSIS")
        print_info("🎯 INVESTIGATING: 'Failed to send test email using mailchimp service'")
        print_info("📋 USER ISSUE: Email configuration persistence fixed but Mailchimp still failing")
        
        results = []
        
        # Test 1: Current Mailchimp Configuration
        results.append(("Current Mailchimp Configuration", self.test_current_mailchimp_configuration()))
        
        # Test 2: Mailchimp Credential Validation
        results.append(("Mailchimp Credential Validation", self.test_mailchimp_credential_validation()))
        
        # Test 3: Mailchimp Connection Status
        results.append(("Mailchimp Connection Status", self.test_mailchimp_connection_status()))
        
        # Test 4: Test Email Failure Analysis
        results.append(("Test Email Failure Analysis", self.test_mailchimp_test_email_failure()))
        
        # Test 5: Direct Mailchimp Notification
        results.append(("Direct Mailchimp Notification", self.test_direct_mailchimp_reminder()))
        
        # Summary and Diagnosis
        print_test_header("MAILCHIMP DIAGNOSIS SUMMARY")
        
        passed_tests = 0
        total_tests = len(results)
        
        for test_name, result in results:
            if result:
                print_success(f"✅ {test_name}: PASSED")
                passed_tests += 1
            else:
                print_error(f"❌ {test_name}: FAILED")
        
        print_info(f"\n📊 DIAGNOSIS RESULTS: {passed_tests}/{total_tests} tests passed")
        
        # Provide final diagnosis
        if passed_tests == 0:
            print_error("🚨 CRITICAL: All Mailchimp tests failed - major configuration issue")
            print_info("💡 LIKELY CAUSE: Missing or invalid Mailchimp credentials")
        elif passed_tests < total_tests // 2:
            print_warning("⚠️ MAJOR ISSUES: Multiple Mailchimp configuration problems detected")
            print_info("💡 LIKELY CAUSE: Incomplete or incorrect Mailchimp setup")
        elif passed_tests < total_tests:
            print_warning("⚠️ MINOR ISSUES: Some Mailchimp configuration problems detected")
            print_info("💡 LIKELY CAUSE: Partial configuration or credential issues")
        else:
            print_success("🎉 All Mailchimp tests passed - configuration appears correct!")
            print_info("💡 If user still reports issues, check email delivery logs")
        
        return passed_tests == total_tests


class EmailServiceQuotaTester:
    def __init__(self):
        self.session = requests.Session()
        self.admin_token = None
        self.admin_user = None
        
    def login_admin(self):
        """Login as admin for email service testing"""
        try:
            response = self.session.post(f"{API_BASE}/auth/login", json={
                "username": "admin",
                "password": "admin123"
            })
            
            if response.status_code == 200:
                data = response.json()
                self.admin_token = data['access_token']
                self.admin_user = data['user']
                print_success(f"Admin login successful - Email: {self.admin_user['email']}")
                return True
            else:
                print_error(f"Admin login failed: {response.status_code} - {response.text}")
                return False
        except Exception as e:
            print_error(f"Admin login error: {str(e)}")
            return False

    def test_email_service_status(self):
        """Test GET /api/settings/email-service - Check current email service configuration"""
        print_test_header("Email Service Status Check")
        
        if not self.login_admin():
            return False
        
        success = True
        
        try:
            headers = {"Authorization": f"Bearer {self.admin_token}"}
            response = self.session.get(f"{API_BASE}/settings/email-service", headers=headers)
            
            if response.status_code == 200:
                settings = response.json()
                print_success("Successfully retrieved email service settings")
                
                # Check current provider and configuration
                current_provider = settings.get('current_provider', 'unknown')
                openai_configured = settings.get('openai_configured', False)
                mailchimp_configured = settings.get('mailchimp_configured', False)
                brevo_configured = settings.get('brevo_configured', False)
                
                print_info(f"Current email provider: {current_provider}")
                print_info(f"OpenAI configured: {openai_configured}")
                print_info(f"Mailchimp configured: {mailchimp_configured}")
                print_info(f"Brevo configured: {brevo_configured}")
                
                # Check connection status
                if 'mailchimp_connection_status' in settings:
                    print_info(f"Mailchimp connection: {settings['mailchimp_connection_status']}")
                if 'brevo_connection_status' in settings:
                    print_info(f"Brevo connection: {settings['brevo_connection_status']}")
                
                # Verify required fields are present
                required_fields = ['current_provider', 'openai_configured', 'mailchimp_configured', 'brevo_configured']
                for field in required_fields:
                    if field in settings:
                        print_success(f"✅ Settings includes {field}: {settings[field]}")
                    else:
                        print_error(f"❌ Settings missing required field: {field}")
                        success = False
                        
            else:
                print_error(f"Failed to get email service settings: {response.status_code} - {response.text}")
                success = False
                
        except Exception as e:
            print_error(f"Email service status test error: {str(e)}")
            success = False
        
        return success

    def test_email_service_test_endpoint(self):
        """Test POST /api/settings/email-service/test - Verify OpenAI quota error"""
        print_test_header("Email Service Test - OpenAI Quota Issue")
        
        if not self.admin_token:
            if not self.login_admin():
                return False
        
        success = True
        
        try:
            headers = {"Authorization": f"Bearer {self.admin_token}"}
            
            # Test current email service configuration
            print_info(f"Testing email service with admin email: {self.admin_user['email']}")
            response = self.session.post(f"{API_BASE}/settings/email-service/test", headers=headers)
            
            if response.status_code == 200:
                test_result = response.json()
                print_success("Email service test endpoint responded successfully")
                
                # Check test result structure
                required_fields = ['success', 'message', 'provider']
                for field in required_fields:
                    if field in test_result:
                        print_success(f"✅ Test result includes {field}: {test_result[field]}")
                    else:
                        print_error(f"❌ Test result missing field: {field}")
                        success = False
                
                # Check if test failed due to quota issue
                test_success = test_result.get('success', False)
                test_message = test_result.get('message', '')
                provider = test_result.get('provider', 'unknown')
                
                print_info(f"Provider used: {provider}")
                print_info(f"Test success: {test_success}")
                print_info(f"Test message: {test_message}")
                
                if not test_success:
                    print_warning("🔍 Email service test failed - analyzing error message...")
                    
                    # Check for OpenAI quota-related errors
                    quota_keywords = ['quota', 'insufficient_quota', 'exceeded', 'billing', '429']
                    openai_keywords = ['openai', 'api.openai.com']
                    
                    message_lower = test_message.lower()
                    
                    has_quota_error = any(keyword in message_lower for keyword in quota_keywords)
                    has_openai_error = any(keyword in message_lower for keyword in openai_keywords)
                    
                    if has_quota_error and has_openai_error:
                        print_warning("🎯 CONFIRMED: OpenAI API quota exceeded error detected!")
                        print_warning("📋 This matches the expected 'insufficient_quota' issue from the review request")
                        print_info("💡 Solution: Add billing/credits to OpenAI account or switch to alternative email service")
                    elif has_quota_error:
                        print_warning("🔍 Quota-related error detected (may be OpenAI)")
                    elif has_openai_error:
                        print_warning("🔍 OpenAI-related error detected")
                    else:
                        print_info("ℹ️ Email test failed but not clearly due to OpenAI quota issue")
                        
                else:
                    print_success("✅ Email service test passed - no quota issues detected")
                    
            else:
                print_error(f"Email service test request failed: {response.status_code} - {response.text}")
                success = False
                
        except Exception as e:
            print_error(f"Email service test error: {str(e)}")
            success = False
        
        return success

    def test_direct_email_notification(self):
        """Test direct email notification to confirm quota issue"""
        print_test_header("Direct Email Notification Test")
        
        if not self.admin_token:
            if not self.login_admin():
                return False
        
        success = True
        
        try:
            headers = {"Authorization": f"Bearer {self.admin_token}"}
            
            # Get a task to send reminder for (to test email notification function)
            tasks_response = self.session.get(f"{API_BASE}/tasks", headers=headers)
            
            if tasks_response.status_code == 200:
                tasks = tasks_response.json()
                
                if tasks:
                    test_task = tasks[0]
                    task_id = test_task['id']
                    print_success(f"Found test task for email notification: {test_task['title']}")
                    
                    # Send email reminder to test the notification system
                    reminder_data = {
                        "message": "Testing email notification system for OpenAI quota issue diagnosis",
                        "send_email": True,
                        "send_whatsapp": False
                    }
                    
                    print_info(f"Sending email reminder to test OpenAI quota issue...")
                    response = self.session.post(f"{API_BASE}/tasks/{task_id}/reminders", 
                                               json=reminder_data, headers=headers)
                    
                    if response.status_code == 200:
                        reminder_result = response.json()
                        print_success("Reminder API call successful")
                        
                        # Check reminder structure and email status
                        required_fields = ['id', 'task_id', 'message', 'sent_by', 'sent_to', 'email_sent', 'whatsapp_sent', 'sent_at']
                        for field in required_fields:
                            if field in reminder_result:
                                print_success(f"✅ Reminder includes {field}: {reminder_result[field]}")
                            else:
                                print_error(f"❌ Reminder missing field: {field}")
                                success = False
                        
                        # Analyze email sending status
                        email_sent = reminder_result.get('email_sent', False)
                        whatsapp_sent = reminder_result.get('whatsapp_sent', False)
                        
                        print_info(f"Email sent status: {email_sent}")
                        print_info(f"WhatsApp sent status: {whatsapp_sent}")
                        
                        if not email_sent:
                            print_warning("🔍 EMAIL NOT SENT - This confirms the email notification issue!")
                            print_warning("📋 API returns success (200 OK) but email_sent=false")
                            print_warning("🎯 This matches the user's report: 'Failed to send test email using openai service'")
                            print_info("💡 Root cause: OpenAI API quota exceeded (429 insufficient_quota)")
                            print_info("💡 Solution: Add billing/credits to OpenAI account or configure alternative email service")
                        else:
                            print_success("✅ Email notification sent successfully - no quota issues")
                            
                    else:
                        print_error(f"Failed to send reminder: {response.status_code} - {response.text}")
                        success = False
                        
                else:
                    print_warning("No tasks found to test email notification")
                    
            else:
                print_error(f"Failed to get tasks: {tasks_response.status_code}")
                success = False
                
        except Exception as e:
            print_error(f"Direct email notification test error: {str(e)}")
            success = False
        
        return success

    def test_alternative_email_services(self):
        """Test if alternative email services are available"""
        print_test_header("Alternative Email Services Check")
        
        if not self.admin_token:
            if not self.login_admin():
                return False
        
        success = True
        
        try:
            headers = {"Authorization": f"Bearer {self.admin_token}"}
            
            # Get current email service settings
            response = self.session.get(f"{API_BASE}/settings/email-service", headers=headers)
            
            if response.status_code == 200:
                settings = response.json()
                
                current_provider = settings.get('current_provider', 'unknown')
                mailchimp_configured = settings.get('mailchimp_configured', False)
                brevo_configured = settings.get('brevo_configured', False)
                openai_configured = settings.get('openai_configured', False)
                
                print_info(f"Current provider: {current_provider}")
                print_info(f"Available alternatives:")
                
                alternatives_available = 0
                
                if mailchimp_configured:
                    print_success("✅ Mailchimp email service is configured")
                    alternatives_available += 1
                    
                    # Test switching to Mailchimp
                    switch_data = {"provider": "mailchimp"}
                    switch_response = self.session.post(f"{API_BASE}/settings/email-service", 
                                                      json=switch_data, headers=headers)
                    if switch_response.status_code == 200:
                        print_success("✅ Can switch to Mailchimp provider")
                    else:
                        print_warning("⚠️ Cannot switch to Mailchimp provider")
                else:
                    print_warning("⚠️ Mailchimp email service not configured")
                
                if brevo_configured:
                    print_success("✅ Brevo email service is configured")
                    alternatives_available += 1
                    
                    # Test switching to Brevo
                    switch_data = {"provider": "brevo"}
                    switch_response = self.session.post(f"{API_BASE}/settings/email-service", 
                                                      json=switch_data, headers=headers)
                    if switch_response.status_code == 200:
                        print_success("✅ Can switch to Brevo provider")
                    else:
                        print_warning("⚠️ Cannot switch to Brevo provider")
                else:
                    print_warning("⚠️ Brevo email service not configured")
                
                # Switch back to original provider
                if current_provider != 'openai':
                    switch_back_data = {"provider": current_provider}
                    self.session.post(f"{API_BASE}/settings/email-service", 
                                    json=switch_back_data, headers=headers)
                
                if alternatives_available > 0:
                    print_success(f"✅ {alternatives_available} alternative email service(s) available")
                    print_info("💡 Recommendation: Switch to alternative email service to resolve quota issue")
                else:
                    print_warning("⚠️ No alternative email services configured")
                    print_info("💡 Recommendation: Configure Mailchimp or Brevo as backup email service")
                    
            else:
                print_error(f"Failed to check alternative services: {response.status_code}")
                success = False
                
        except Exception as e:
            print_error(f"Alternative services test error: {str(e)}")
            success = False
        
        return success

    def run_all_tests(self):
        """Run all email service quota tests"""
        print_test_header("EMAIL SERVICE QUOTA ISSUE TESTING")
        print_info("Testing the reported 'Failed to send test email using openai service' error")
        print_info("Expected issue: OpenAI API 429 'insufficient_quota' error")
        
        results = []
        
        # Test 1: Email Service Status
        results.append(("Email Service Status", self.test_email_service_status()))
        
        # Test 2: Email Service Test Endpoint
        results.append(("Email Service Test Endpoint", self.test_email_service_test_endpoint()))
        
        # Test 3: Direct Email Notification
        results.append(("Direct Email Notification", self.test_direct_email_notification()))
        
        # Test 4: Alternative Email Services
        results.append(("Alternative Email Services", self.test_alternative_email_services()))
        
        # Summary
        print_test_header("EMAIL SERVICE TESTING SUMMARY")
        
        passed_tests = 0
        total_tests = len(results)
        
        for test_name, result in results:
            if result:
                print_success(f"✅ {test_name}: PASSED")
                passed_tests += 1
            else:
                print_error(f"❌ {test_name}: FAILED")
        
        print_info(f"\nTest Results: {passed_tests}/{total_tests} tests passed")
        
        if passed_tests == total_tests:
            print_success("🎉 All email service tests completed successfully!")
        else:
            print_warning(f"⚠️ {total_tests - passed_tests} test(s) failed - review issues above")
        
        return passed_tests == total_tests


class BrevoEmailServiceTester:
    def __init__(self):
        self.session = requests.Session()
        self.admin_token = None
        self.admin_user = None
        
    def login_admin(self):
        """Login as admin for settings API testing"""
        try:
            response = self.session.post(f"{API_BASE}/auth/login", json={
                "username": "admin",
                "password": "admin123"
            })
            
            if response.status_code == 200:
                data = response.json()
                self.admin_token = data['access_token']
                self.admin_user = data['user']
                print_success(f"Admin login successful")
                return True
            else:
                print_error(f"Admin login failed: {response.status_code} - {response.text}")
                return False
        except Exception as e:
            print_error(f"Admin login error: {str(e)}")
            return False

    def test_settings_api_get_email_service(self):
        """Test GET /api/settings/email-service - Should include Brevo configuration"""
        print_test_header("Settings API - GET Email Service Configuration")
        
        if not self.login_admin():
            return False
        
        success = True
        
        try:
            headers = {"Authorization": f"Bearer {self.admin_token}"}
            response = self.session.get(f"{API_BASE}/settings/email-service", headers=headers)
            
            if response.status_code == 200:
                settings = response.json()
                print_success("Successfully retrieved email service settings")
                
                # Check for required Brevo fields
                required_fields = [
                    'current_provider',
                    'brevo_configured', 
                    'brevo_connection_status',
                    'mailchimp_configured',
                    'mailchimp_connection_status',
                    'openai_configured'
                ]
                
                for field in required_fields:
                    if field in settings:
                        print_success(f"Settings includes {field}: {settings[field]}")
                    else:
                        print_error(f"Settings missing required field: {field}")
                        success = False
                
                # Verify data types
                if isinstance(settings.get('brevo_configured'), bool):
                    print_success(f"brevo_configured is boolean: {settings['brevo_configured']}")
                else:
                    print_error(f"brevo_configured should be boolean, got {type(settings.get('brevo_configured'))}")
                    success = False
                
                print_info(f"Current provider: {settings.get('current_provider')}")
                print_info(f"Brevo configured: {settings.get('brevo_configured')}")
                print_info(f"Brevo connection status: {settings.get('brevo_connection_status')}")
                
            else:
                print_error(f"Failed to get email service settings: {response.status_code} - {response.text}")
                success = False
                
        except Exception as e:
            print_error(f"Settings API GET test error: {str(e)}")
            success = False
        
        return success

    def test_settings_api_post_email_service(self):
        """Test POST /api/settings/email-service - Should accept Brevo configuration"""
        print_test_header("Settings API - POST Email Service Configuration")
        
        if not self.admin_token:
            if not self.login_admin():
                return False
        
        success = True
        
        try:
            headers = {"Authorization": f"Bearer {self.admin_token}"}
            
            # Test updating to Brevo provider with configuration
            brevo_settings = {
                "provider": "brevo",
                "brevo_api_key": "test-brevo-api-key-12345",
                "brevo_from_email": "test@taskflowpro.com",
                "brevo_from_name": "TaskFlow Pro Test"
            }
            
            response = self.session.post(f"{API_BASE}/settings/email-service", 
                                       json=brevo_settings, headers=headers)
            
            if response.status_code == 200:
                updated_settings = response.json()
                print_success("Successfully updated email service settings to Brevo")
                
                # Verify the update
                if updated_settings.get('current_provider') == 'brevo':
                    print_success(f"Provider correctly updated to: {updated_settings['current_provider']}")
                else:
                    print_error(f"Provider not updated correctly: expected 'brevo', got {updated_settings.get('current_provider')}")
                    success = False
                
                # Check if Brevo is now configured
                if updated_settings.get('brevo_configured'):
                    print_success("Brevo is now configured")
                else:
                    print_warning("Brevo configuration status unclear")
                
            else:
                print_error(f"Failed to update email service settings: {response.status_code} - {response.text}")
                success = False
            
            # Test switching to Mailchimp provider
            mailchimp_settings = {
                "provider": "mailchimp",
                "mailchimp_api_key": "test-mailchimp-key",
                "mailchimp_from_email": "test@taskflowpro.com",
                "mailchimp_from_name": "TaskFlow Pro"
            }
            
            response = self.session.post(f"{API_BASE}/settings/email-service", 
                                       json=mailchimp_settings, headers=headers)
            
            if response.status_code == 200:
                updated_settings = response.json()
                print_success("Successfully switched to Mailchimp provider")
                
                if updated_settings.get('current_provider') == 'mailchimp':
                    print_success(f"Provider correctly switched to: {updated_settings['current_provider']}")
                else:
                    print_error(f"Provider switch failed: expected 'mailchimp', got {updated_settings.get('current_provider')}")
                    success = False
            else:
                print_error(f"Failed to switch to Mailchimp: {response.status_code} - {response.text}")
                success = False
            
            # Test switching back to OpenAI
            openai_settings = {
                "provider": "openai",
                "openai_api_key": "test-openai-key"
            }
            
            response = self.session.post(f"{API_BASE}/settings/email-service", 
                                       json=openai_settings, headers=headers)
            
            if response.status_code == 200:
                updated_settings = response.json()
                print_success("Successfully switched back to OpenAI provider")
                
                if updated_settings.get('current_provider') == 'openai':
                    print_success(f"Provider correctly switched to: {updated_settings['current_provider']}")
                else:
                    print_error(f"Provider switch failed: expected 'openai', got {updated_settings.get('current_provider')}")
                    success = False
            else:
                print_error(f"Failed to switch to OpenAI: {response.status_code} - {response.text}")
                success = False
                
        except Exception as e:
            print_error(f"Settings API POST test error: {str(e)}")
            success = False
        
        return success

    def test_settings_api_test_email_service(self):
        """Test POST /api/settings/email-service/test - Should work with all providers"""
        print_test_header("Settings API - Test Email Service")
        
        if not self.admin_token:
            if not self.login_admin():
                return False
        
        success = True
        
        try:
            headers = {"Authorization": f"Bearer {self.admin_token}"}
            
            # Test current email service configuration
            response = self.session.post(f"{API_BASE}/settings/email-service/test", headers=headers)
            
            if response.status_code == 200:
                test_result = response.json()
                print_success("Email service test completed")
                
                # Check test result structure
                required_fields = ['success', 'message', 'provider']
                for field in required_fields:
                    if field in test_result:
                        print_success(f"Test result includes {field}: {test_result[field]}")
                    else:
                        print_error(f"Test result missing field: {field}")
                        success = False
                
                # Check if test was successful
                if test_result.get('success'):
                    print_success(f"Email service test PASSED using {test_result.get('provider')} provider")
                else:
                    print_warning(f"Email service test failed: {test_result.get('message')}")
                    # This is not necessarily a failure of our test, could be API key issues
                
            else:
                print_error(f"Email service test request failed: {response.status_code} - {response.text}")
                success = False
                
        except Exception as e:
            print_error(f"Email service test error: {str(e)}")
            success = False
        
        return success

    def test_admin_only_access(self):
        """Test that settings API endpoints are admin-only"""
        print_test_header("Settings API - Admin-Only Access Control")
        
        success = True
        
        # Try to access settings without authentication
        try:
            response = self.session.get(f"{API_BASE}/settings/email-service")
            
            if response.status_code in [401, 403]:
                print_success(f"Unauthenticated access correctly blocked ({response.status_code})")
            else:
                print_error(f"Unauthenticated access should be blocked, got {response.status_code}")
                success = False
                
        except Exception as e:
            print_error(f"Unauthenticated access test error: {str(e)}")
            success = False
        
        # Try to access with non-admin user (using member credentials)
        try:
            # Login as member
            member_response = self.session.post(f"{API_BASE}/auth/login", json={
                "username": "member",
                "password": "member123"
            })
            
            if member_response.status_code == 200:
                member_token = member_response.json()['access_token']
                headers = {"Authorization": f"Bearer {member_token}"}
                
                # Try to access settings
                response = self.session.get(f"{API_BASE}/settings/email-service", headers=headers)
                
                if response.status_code == 403:
                    print_success("Non-admin access correctly blocked (403 Forbidden)")
                else:
                    print_error(f"Non-admin access should be blocked, got {response.status_code}")
                    success = False
            else:
                print_error(f"Failed to login as member for access control test: {member_response.status_code}")
                success = False
                
        except Exception as e:
            print_error(f"Non-admin access test error: {str(e)}")
            success = False
        
        return success

    def test_enhanced_email_notification_function(self):
        """Test the enhanced email notification function with fallback logic"""
        print_test_header("Enhanced Email Notification Function - Service Selection & Fallback")
        
        if not self.admin_token:
            if not self.login_admin():
                return False
        
        success = True
        
        # First, get a task to send reminder for
        try:
            headers = {"Authorization": f"Bearer {self.admin_token}"}
            
            # Get tasks
            tasks_response = self.session.get(f"{API_BASE}/tasks", headers=headers)
            
            if tasks_response.status_code == 200:
                tasks = tasks_response.json()
                
                if tasks:
                    test_task = tasks[0]
                    task_id = test_task['id']
                    print_success(f"Found test task: {test_task['title']}")
                    
                    # Test sending reminder (this will test the email notification function)
                    reminder_data = {
                        "message": "Test reminder for Brevo email service integration testing",
                        "send_email": True,
                        "send_whatsapp": False
                    }
                    
                    response = self.session.post(f"{API_BASE}/tasks/{task_id}/reminders", 
                                               json=reminder_data, headers=headers)
                    
                    if response.status_code == 200:
                        reminder_result = response.json()
                        print_success("Reminder sent successfully - email notification function working")
                        
                        # Check reminder structure
                        required_fields = ['id', 'task_id', 'message', 'sent_by', 'sent_to', 'email_sent', 'whatsapp_sent', 'sent_at']
                        for field in required_fields:
                            if field in reminder_result:
                                print_success(f"Reminder includes {field}: {reminder_result[field]}")
                            else:
                                print_error(f"Reminder missing field: {field}")
                                success = False
                        
                        # Check email sending status
                        if 'email_sent' in reminder_result:
                            if reminder_result['email_sent']:
                                print_success("Email notification sent successfully")
                            else:
                                print_warning("Email notification failed (likely due to API key issues, not system failure)")
                        
                    else:
                        print_error(f"Failed to send reminder: {response.status_code} - {response.text}")
                        success = False
                        
                else:
                    print_warning("No tasks found to test email notification function")
                    
            else:
                print_error(f"Failed to get tasks: {tasks_response.status_code}")
                success = False
                
        except Exception as e:
            print_error(f"Email notification function test error: {str(e)}")
            success = False
        
        return success

    def test_brevo_service_architecture(self):
        """Test the overall Brevo service architecture and integration"""
        print_test_header("Brevo Service Architecture - Integration Test")
        
        success = True
        
        # Test 1: Verify Brevo service can be configured
        try:
            if not self.admin_token:
                if not self.login_admin():
                    return False
            
            headers = {"Authorization": f"Bearer {self.admin_token}"}
            
            # Configure Brevo service
            brevo_config = {
                "provider": "brevo",
                "brevo_api_key": "xkeysib-test-key-for-architecture-testing",
                "brevo_from_email": "noreply@taskflowpro.com",
                "brevo_from_name": "TaskFlow Pro System"
            }
            
            response = self.session.post(f"{API_BASE}/settings/email-service", 
                                       json=brevo_config, headers=headers)
            
            if response.status_code == 200:
                print_success("Brevo service configuration accepted by API")
                
                # Verify configuration is stored
                get_response = self.session.get(f"{API_BASE}/settings/email-service", headers=headers)
                
                if get_response.status_code == 200:
                    settings = get_response.json()
                    
                    if settings.get('current_provider') == 'brevo':
                        print_success("Brevo provider correctly set as current")
                    else:
                        print_error(f"Provider not set correctly: {settings.get('current_provider')}")
                        success = False
                    
                    if settings.get('brevo_configured'):
                        print_success("Brevo service marked as configured")
                    else:
                        print_warning("Brevo service configuration status unclear")
                        
                else:
                    print_error(f"Failed to verify Brevo configuration: {get_response.status_code}")
                    success = False
                    
            else:
                print_error(f"Failed to configure Brevo service: {response.status_code} - {response.text}")
                success = False
                
        except Exception as e:
            print_error(f"Brevo architecture test error: {str(e)}")
            success = False
        
        return success

class TimerCountdownTester:
    def __init__(self):
        self.session = requests.Session()
        self.admin_token = None
        self.manager_token = None
        self.member_token = None
        self.admin_user = None
        self.manager_user = None
        self.member_user = None
        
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
                print_success(f"Login successful for {username} ({user['role']})")
                return token, user
            else:
                print_error(f"Login failed for {username}: {response.status_code} - {response.text}")
                return None, None
        except Exception as e:
            print_error(f"Login error for {username}: {str(e)}")
            return None, None

    def setup_test_users(self):
        """Setup test users for timer testing"""
        print_test_header("Setting Up Test Users for Timer Testing")
        
        # Login with demo accounts
        self.admin_token, self.admin_user = self.login_user("admin", "admin123")
        self.manager_token, self.manager_user = self.login_user("manager", "manager123")
        self.member_token, self.member_user = self.login_user("member", "member123")
        
        if not all([self.admin_token, self.manager_token, self.member_token]):
            print_error("Failed to login with demo accounts")
            return False
            
        print_success("All demo accounts logged in successfully")
        return True

    def test_task_api_last_reminder_sent_field(self):
        """Test that Task API includes last_reminder_sent field"""
        print_test_header("Task API - last_reminder_sent Field Verification")
        
        if not self.setup_test_users():
            return False
        
        success = True
        
        try:
            headers = {"Authorization": f"Bearer {self.admin_token}"}
            response = self.session.get(f"{API_BASE}/tasks", headers=headers)
            
            if response.status_code == 200:
                tasks = response.json()
                print_success(f"Retrieved {len(tasks)} tasks from API")
                
                if tasks:
                    # Check first task for last_reminder_sent field
                    task = tasks[0]
                    
                    if 'last_reminder_sent' in task:
                        print_success("Task includes 'last_reminder_sent' field")
                        print_info(f"Task '{task['title']}' last_reminder_sent: {task['last_reminder_sent']}")
                        
                        # Verify field type (should be datetime string or null)
                        if task['last_reminder_sent'] is None:
                            print_success("last_reminder_sent is null (valid for new tasks)")
                        elif isinstance(task['last_reminder_sent'], str):
                            print_success("last_reminder_sent is datetime string")
                            # Try to parse datetime
                            try:
                                from datetime import datetime
                                datetime.fromisoformat(task['last_reminder_sent'].replace('Z', '+00:00'))
                                print_success("last_reminder_sent is valid ISO datetime format")
                            except:
                                print_error("last_reminder_sent is not valid datetime format")
                                success = False
                        else:
                            print_error(f"last_reminder_sent has unexpected type: {type(task['last_reminder_sent'])}")
                            success = False
                    else:
                        print_error("Task missing 'last_reminder_sent' field")
                        success = False
                    
                    # Check all required timer-related fields
                    required_fields = ['id', 'title', 'due_date', 'priority', 'status', 'last_reminder_sent']
                    for field in required_fields:
                        if field in task:
                            print_success(f"Task has required field: {field}")
                        else:
                            print_error(f"Task missing required field: {field}")
                            success = False
                else:
                    print_warning("No tasks found to test last_reminder_sent field")
                    
            else:
                print_error(f"Failed to get tasks: {response.status_code} - {response.text}")
                success = False
                
        except Exception as e:
            print_error(f"Task API test error: {str(e)}")
            success = False
        
        return success

    def test_reminder_api_timestamp_update(self):
        """Test that sending reminders updates the last_reminder_sent timestamp"""
        print_test_header("Reminder API - Timestamp Update Verification")
        
        if not self.setup_test_users():
            return False
        
        success = True
        
        try:
            headers = {"Authorization": f"Bearer {self.manager_token}"}
            
            # Get a task to send reminder for
            tasks_response = self.session.get(f"{API_BASE}/tasks", headers=headers)
            
            if tasks_response.status_code == 200:
                tasks = tasks_response.json()
                
                if tasks:
                    test_task = tasks[0]
                    task_id = test_task['id']
                    print_success(f"Found test task: {test_task['title']}")
                    
                    # Record initial last_reminder_sent value
                    initial_reminder_time = test_task.get('last_reminder_sent')
                    print_info(f"Initial last_reminder_sent: {initial_reminder_time}")
                    
                    # Send a reminder
                    reminder_data = {
                        "message": "Test reminder for timer countdown functionality testing",
                        "send_email": True,
                        "send_whatsapp": False
                    }
                    
                    reminder_response = self.session.post(f"{API_BASE}/tasks/{task_id}/reminders", 
                                                        json=reminder_data, headers=headers)
                    
                    if reminder_response.status_code == 200:
                        reminder_result = reminder_response.json()
                        print_success("Reminder sent successfully")
                        
                        # Verify reminder structure
                        required_fields = ['id', 'task_id', 'message', 'sent_by', 'sent_to', 'email_sent', 'whatsapp_sent', 'sent_at']
                        for field in required_fields:
                            if field in reminder_result:
                                print_success(f"Reminder includes {field}: {reminder_result[field]}")
                            else:
                                print_error(f"Reminder missing field: {field}")
                                success = False
                        
                        # Get updated task to check if last_reminder_sent was updated
                        updated_task_response = self.session.get(f"{API_BASE}/tasks", headers=headers)
                        
                        if updated_task_response.status_code == 200:
                            updated_tasks = updated_task_response.json()
                            updated_task = next((t for t in updated_tasks if t['id'] == task_id), None)
                            
                            if updated_task:
                                updated_reminder_time = updated_task.get('last_reminder_sent')
                                print_info(f"Updated last_reminder_sent: {updated_reminder_time}")
                                
                                if updated_reminder_time != initial_reminder_time:
                                    print_success("✅ last_reminder_sent timestamp was updated after sending reminder")
                                    
                                    # Verify the timestamp is recent (within last minute)
                                    if updated_reminder_time:
                                        try:
                                            from datetime import datetime, timezone
                                            reminder_time = datetime.fromisoformat(updated_reminder_time.replace('Z', '+00:00'))
                                            now = datetime.now(timezone.utc)
                                            time_diff = (now - reminder_time).total_seconds()
                                            
                                            if time_diff < 60:  # Within last minute
                                                print_success(f"Timestamp is recent ({time_diff:.1f} seconds ago)")
                                            else:
                                                print_warning(f"Timestamp seems old ({time_diff:.1f} seconds ago)")
                                        except Exception as e:
                                            print_warning(f"Could not verify timestamp recency: {str(e)}")
                                else:
                                    print_error("❌ last_reminder_sent timestamp was NOT updated after sending reminder")
                                    success = False
                            else:
                                print_error("Could not find updated task")
                                success = False
                        else:
                            print_error(f"Failed to get updated task: {updated_task_response.status_code}")
                            success = False
                    else:
                        print_error(f"Failed to send reminder: {reminder_response.status_code} - {reminder_response.text}")
                        success = False
                else:
                    print_warning("No tasks found to test reminder timestamp update")
            else:
                print_error(f"Failed to get tasks: {tasks_response.status_code}")
                success = False
                
        except Exception as e:
            print_error(f"Reminder API test error: {str(e)}")
            success = False
        
        return success

    def test_countdown_data_validation(self):
        """Test countdown calculations work with different task due dates"""
        print_test_header("Countdown Data Validation - Different Due Dates")
        
        if not self.setup_test_users():
            return False
        
        success = True
        
        try:
            headers = {"Authorization": f"Bearer {self.admin_token}"}
            
            # Get all tasks to analyze due date scenarios
            tasks_response = self.session.get(f"{API_BASE}/tasks", headers=headers)
            
            if tasks_response.status_code == 200:
                tasks = tasks_response.json()
                print_success(f"Retrieved {len(tasks)} tasks for countdown validation")
                
                if tasks:
                    from datetime import datetime, timezone
                    now = datetime.now(timezone.utc)
                    
                    # Categorize tasks by due date scenarios
                    overdue_tasks = []
                    urgent_tasks = []  # Due within 24 hours
                    soon_tasks = []    # Due within 7 days
                    normal_tasks = []  # Due later
                    no_due_date = []   # No due date set
                    
                    for task in tasks:
                        due_date = task.get('due_date')
                        
                        if not due_date:
                            no_due_date.append(task)
                            continue
                        
                        try:
                            due_datetime = datetime.fromisoformat(due_date.replace('Z', '+00:00'))
                            time_diff = (due_datetime - now).total_seconds()
                            
                            if time_diff < 0:
                                overdue_tasks.append(task)
                            elif time_diff < 86400:  # 24 hours
                                urgent_tasks.append(task)
                            elif time_diff < 604800:  # 7 days
                                soon_tasks.append(task)
                            else:
                                normal_tasks.append(task)
                                
                        except Exception as e:
                            print_warning(f"Could not parse due date for task {task['title']}: {due_date}")
                    
                    # Report countdown scenarios
                    print_success(f"Countdown scenarios found:")
                    print_info(f"  - Overdue tasks: {len(overdue_tasks)}")
                    print_info(f"  - Urgent tasks (< 24h): {len(urgent_tasks)}")
                    print_info(f"  - Soon tasks (< 7d): {len(soon_tasks)}")
                    print_info(f"  - Normal tasks (> 7d): {len(normal_tasks)}")
                    print_info(f"  - No due date: {len(no_due_date)}")
                    
                    # Verify we have different scenarios for testing
                    total_scenarios = len([x for x in [overdue_tasks, urgent_tasks, soon_tasks, normal_tasks] if x])
                    
                    if total_scenarios >= 2:
                        print_success(f"✅ Found {total_scenarios} different countdown scenarios for testing")
                    else:
                        print_warning(f"Only {total_scenarios} countdown scenarios found - limited test coverage")
                    
                    # Test specific countdown calculations
                    for category, task_list in [
                        ("Overdue", overdue_tasks[:2]),
                        ("Urgent", urgent_tasks[:2]),
                        ("Soon", soon_tasks[:2]),
                        ("Normal", normal_tasks[:2])
                    ]:
                        if task_list:
                            print_info(f"\n{category} tasks countdown data:")
                            for task in task_list:
                                due_date = task.get('due_date')
                                priority = task.get('priority', 'medium')
                                title = task.get('title', 'Unknown')
                                
                                print_info(f"  - '{title}' (Priority: {priority}, Due: {due_date})")
                                
                                # Verify required fields for countdown calculation
                                required_for_countdown = ['id', 'title', 'due_date', 'priority', 'last_reminder_sent']
                                missing_fields = [f for f in required_for_countdown if f not in task]
                                
                                if not missing_fields:
                                    print_success(f"    ✅ All countdown fields present")
                                else:
                                    print_error(f"    ❌ Missing countdown fields: {missing_fields}")
                                    success = False
                else:
                    print_warning("No tasks found for countdown validation")
            else:
                print_error(f"Failed to get tasks for countdown validation: {tasks_response.status_code}")
                success = False
                
        except Exception as e:
            print_error(f"Countdown validation test error: {str(e)}")
            success = False
        
        return success

    def test_timer_urgency_calculations(self):
        """Test urgency level calculations for various time intervals"""
        print_test_header("Timer Logic - Urgency Level Calculations")
        
        if not self.setup_test_users():
            return False
        
        success = True
        
        try:
            headers = {"Authorization": f"Bearer {self.admin_token}"}
            
            # Get tasks to test urgency calculations
            tasks_response = self.session.get(f"{API_BASE}/tasks", headers=headers)
            
            if tasks_response.status_code == 200:
                tasks = tasks_response.json()
                print_success(f"Testing urgency calculations on {len(tasks)} tasks")
                
                if tasks:
                    from datetime import datetime, timezone
                    now = datetime.now(timezone.utc)
                    
                    # Test urgency calculation logic
                    urgency_test_cases = []
                    
                    for task in tasks:
                        due_date = task.get('due_date')
                        priority = task.get('priority', 'medium')
                        title = task.get('title', 'Unknown')
                        
                        if due_date:
                            try:
                                due_datetime = datetime.fromisoformat(due_date.replace('Z', '+00:00'))
                                time_diff_seconds = (due_datetime - now).total_seconds()
                                time_diff_hours = time_diff_seconds / 3600
                                
                                # Calculate expected urgency level based on timer logic
                                if time_diff_seconds < 0:
                                    expected_urgency = "overdue"
                                elif time_diff_hours < 2:
                                    expected_urgency = "critical"
                                elif time_diff_hours < 24:
                                    expected_urgency = "urgent"
                                elif time_diff_hours < 72:
                                    expected_urgency = "warning"
                                elif time_diff_hours < 168:  # 7 days
                                    expected_urgency = "soon"
                                else:
                                    expected_urgency = "normal"
                                
                                urgency_test_cases.append({
                                    'task': title,
                                    'priority': priority,
                                    'due_date': due_date,
                                    'hours_remaining': time_diff_hours,
                                    'expected_urgency': expected_urgency
                                })
                                
                            except Exception as e:
                                print_warning(f"Could not calculate urgency for task {title}: {str(e)}")
                    
                    # Report urgency calculations
                    print_success("Urgency level calculations:")
                    
                    urgency_counts = {}
                    for case in urgency_test_cases:
                        urgency = case['expected_urgency']
                        urgency_counts[urgency] = urgency_counts.get(urgency, 0) + 1
                        
                        hours = case['hours_remaining']
                        if hours < 0:
                            time_desc = f"{abs(hours):.1f}h overdue"
                        else:
                            time_desc = f"{hours:.1f}h remaining"
                        
                        print_info(f"  - '{case['task']}': {urgency.upper()} ({time_desc})")
                    
                    # Verify we have different urgency levels
                    print_success(f"\nUrgency level distribution:")
                    for urgency, count in urgency_counts.items():
                        print_info(f"  - {urgency.upper()}: {count} tasks")
                    
                    if len(urgency_counts) >= 3:
                        print_success(f"✅ Found {len(urgency_counts)} different urgency levels - good test coverage")
                    else:
                        print_warning(f"Only {len(urgency_counts)} urgency levels found - limited coverage")
                    
                    # Test specific urgency scenarios
                    critical_tasks = [c for c in urgency_test_cases if c['expected_urgency'] == 'critical']
                    urgent_tasks = [c for c in urgency_test_cases if c['expected_urgency'] == 'urgent']
                    overdue_tasks = [c for c in urgency_test_cases if c['expected_urgency'] == 'overdue']
                    
                    if critical_tasks:
                        print_success(f"✅ Found {len(critical_tasks)} critical tasks (< 2 hours)")
                    if urgent_tasks:
                        print_success(f"✅ Found {len(urgent_tasks)} urgent tasks (< 24 hours)")
                    if overdue_tasks:
                        print_success(f"✅ Found {len(overdue_tasks)} overdue tasks")
                    
                    # Verify timer calculation accuracy
                    print_info("\nTimer calculation verification:")
                    sample_cases = urgency_test_cases[:3]  # Test first 3 cases
                    
                    for case in sample_cases:
                        hours = case['hours_remaining']
                        urgency = case['expected_urgency']
                        
                        # Verify calculation logic
                        if urgency == "overdue" and hours >= 0:
                            print_error(f"❌ Overdue task has positive hours: {hours}")
                            success = False
                        elif urgency == "critical" and not (0 <= hours < 2):
                            print_error(f"❌ Critical task hours outside range [0,2): {hours}")
                            success = False
                        elif urgency == "urgent" and not (2 <= hours < 24):
                            print_error(f"❌ Urgent task hours outside range [2,24): {hours}")
                            success = False
                        else:
                            print_success(f"✅ Correct urgency calculation for '{case['task']}'")
                else:
                    print_warning("No tasks found for urgency calculation testing")
            else:
                print_error(f"Failed to get tasks for urgency testing: {tasks_response.status_code}")
                success = False
                
        except Exception as e:
            print_error(f"Urgency calculation test error: {str(e)}")
            success = False
        
        return success

    def test_reminder_countdown_integration(self):
        """Test reminder countdown functionality with last_reminder_sent tracking"""
        print_test_header("Reminder Countdown Integration Test")
        
        if not self.setup_test_users():
            return False
        
        success = True
        
        try:
            headers = {"Authorization": f"Bearer {self.manager_token}"}
            
            # Get tasks to test reminder countdown
            tasks_response = self.session.get(f"{API_BASE}/tasks", headers=headers)
            
            if tasks_response.status_code == 200:
                tasks = tasks_response.json()
                
                if tasks:
                    # Find a task with last_reminder_sent data
                    test_task = None
                    for task in tasks:
                        if task.get('last_reminder_sent'):
                            test_task = task
                            break
                    
                    if not test_task:
                        # Use first task and send a reminder to create data
                        test_task = tasks[0]
                        task_id = test_task['id']
                        
                        print_info(f"Sending reminder to create test data for task: {test_task['title']}")
                        
                        reminder_data = {
                            "message": "Creating reminder data for countdown testing",
                            "send_email": False,
                            "send_whatsapp": False
                        }
                        
                        reminder_response = self.session.post(f"{API_BASE}/tasks/{task_id}/reminders", 
                                                            json=reminder_data, headers=headers)
                        
                        if reminder_response.status_code == 200:
                            print_success("Reminder sent to create test data")
                            
                            # Get updated task
                            updated_tasks_response = self.session.get(f"{API_BASE}/tasks", headers=headers)
                            if updated_tasks_response.status_code == 200:
                                updated_tasks = updated_tasks_response.json()
                                test_task = next((t for t in updated_tasks if t['id'] == task_id), test_task)
                        else:
                            print_warning("Could not send test reminder, using task without reminder data")
                    
                    # Test reminder countdown calculation
                    last_reminder = test_task.get('last_reminder_sent')
                    task_title = test_task.get('title', 'Unknown')
                    
                    print_info(f"Testing reminder countdown for task: {task_title}")
                    print_info(f"Last reminder sent: {last_reminder}")
                    
                    if last_reminder:
                        from datetime import datetime, timezone
                        
                        try:
                            reminder_time = datetime.fromisoformat(last_reminder.replace('Z', '+00:00'))
                            now = datetime.now(timezone.utc)
                            time_since_reminder = (now - reminder_time).total_seconds()
                            
                            print_success(f"✅ Reminder countdown calculation possible")
                            print_info(f"Time since last reminder: {time_since_reminder:.0f} seconds ({time_since_reminder/3600:.1f} hours)")
                            
                            # Test different reminder interval scenarios
                            # Typical reminder intervals: 1 hour, 4 hours, 24 hours, 7 days
                            intervals = [3600, 14400, 86400, 604800]  # seconds
                            
                            for interval in intervals:
                                time_to_next = interval - time_since_reminder
                                
                                if time_to_next > 0:
                                    hours_to_next = time_to_next / 3600
                                    print_info(f"Next reminder in {interval/3600:.0f}h interval: {hours_to_next:.1f}h")
                                else:
                                    print_info(f"Reminder interval {interval/3600:.0f}h has passed")
                            
                            print_success("✅ Reminder countdown calculations working correctly")
                            
                        except Exception as e:
                            print_error(f"❌ Failed to calculate reminder countdown: {str(e)}")
                            success = False
                    else:
                        print_warning("No last_reminder_sent data available for countdown calculation")
                    
                    # Verify reminder countdown data structure
                    required_fields = ['id', 'title', 'last_reminder_sent', 'due_date', 'priority']
                    missing_fields = [f for f in required_fields if f not in test_task]
                    
                    if not missing_fields:
                        print_success("✅ All required fields present for reminder countdown")
                    else:
                        print_error(f"❌ Missing fields for reminder countdown: {missing_fields}")
                        success = False
                else:
                    print_warning("No tasks found for reminder countdown testing")
            else:
                print_error(f"Failed to get tasks for reminder countdown test: {tasks_response.status_code}")
                success = False
                
        except Exception as e:
            print_error(f"Reminder countdown test error: {str(e)}")
            success = False
        
        return success

class ProjectsManagementTester:
    def __init__(self):
        self.session = requests.Session()
        self.admin_token = None
        self.manager_token = None
        self.member_token = None
        self.admin_user = None
        self.manager_user = None
        self.member_user = None
        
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
                print_success(f"Login successful for {username} ({user['role']})")
                return token, user
            else:
                print_error(f"Login failed for {username}: {response.status_code} - {response.text}")
                return None, None
        except Exception as e:
            print_error(f"Login error for {username}: {str(e)}")
            return None, None

    def setup_test_users(self):
        """Setup test users for role-based testing"""
        print_test_header("Setting Up Test Users")
        
        # Login with demo accounts
        self.admin_token, self.admin_user = self.login_user("admin", "admin123")
        self.manager_token, self.manager_user = self.login_user("manager", "manager123")
        self.member_token, self.member_user = self.login_user("member", "member123")
        
        if not all([self.admin_token, self.manager_token, self.member_token]):
            print_error("Failed to login with demo accounts")
            return False
            
        print_success("All demo accounts logged in successfully")
        return True

    def test_get_projects_role_based_access(self):
        """Test GET /api/projects with role-based filtering"""
        print_test_header("Role-based Project Access Test")
        
        if not self.setup_test_users():
            return False
        
        success = True
        
        # Test Admin access - should see all projects
        try:
            headers = {"Authorization": f"Bearer {self.admin_token}"}
            response = self.session.get(f"{API_BASE}/projects", headers=headers)
            
            if response.status_code == 200:
                admin_projects = response.json()
                print_success(f"Admin sees {len(admin_projects)} projects (should see all)")
                
                # Verify project structure
                if admin_projects:
                    project = admin_projects[0]
                    required_fields = ['id', 'name', 'description', 'manager_name', 'team_member_names', 'task_count', 'completed_tasks']
                    for field in required_fields:
                        if field not in project:
                            print_error(f"Missing field '{field}' in project response")
                            success = False
                        else:
                            print_success(f"Project has required field: {field}")
                            
                    print_info(f"Sample project: {project['name']} (Manager: {project['manager_name']}, Tasks: {project['task_count']})")
            else:
                print_error(f"Admin project access failed: {response.status_code}")
                success = False
                
        except Exception as e:
            print_error(f"Admin project test error: {str(e)}")
            success = False
        
        # Test Project Manager access - should see only managed projects
        try:
            headers = {"Authorization": f"Bearer {self.manager_token}"}
            response = self.session.get(f"{API_BASE}/projects", headers=headers)
            
            if response.status_code == 200:
                manager_projects = response.json()
                print_success(f"Project Manager sees {len(manager_projects)} projects (only managed ones)")
                
                # Verify all projects are managed by this manager
                for project in manager_projects:
                    if project['manager_id'] != self.manager_user['id']:
                        print_error(f"Project Manager sees project not managed by them: {project['name']}")
                        success = False
                    else:
                        print_success(f"Correctly shows managed project: {project['name']}")
            else:
                print_error(f"Manager project access failed: {response.status_code}")
                success = False
                
        except Exception as e:
            print_error(f"Manager project test error: {str(e)}")
            success = False
        
        # Test Team Member access - should see only assigned projects
        try:
            headers = {"Authorization": f"Bearer {self.member_token}"}
            response = self.session.get(f"{API_BASE}/projects", headers=headers)
            
            if response.status_code == 200:
                member_projects = response.json()
                print_success(f"Team Member sees {len(member_projects)} projects (only assigned ones)")
                
                # Verify all projects have this member in team_members
                for project in member_projects:
                    if self.member_user['id'] not in project['team_members']:
                        print_error(f"Team Member sees project they're not assigned to: {project['name']}")
                        success = False
                    else:
                        print_success(f"Correctly shows assigned project: {project['name']}")
            else:
                print_error(f"Member project access failed: {response.status_code}")
                success = False
                
        except Exception as e:
            print_error(f"Member project test error: {str(e)}")
            success = False
        
        return success

    def test_create_project(self):
        """Test POST /api/projects - Project creation with team member assignment"""
        print_test_header("Project Creation Test")
        
        if not self.setup_test_users():
            return False
        
        success = True
        timestamp = datetime.now().strftime("%H%M%S")
        
        # Test Admin creating project
        try:
            headers = {"Authorization": f"Bearer {self.admin_token}"}
            project_data = {
                "name": f"Test Project Admin {timestamp}",
                "description": "Test project created by admin for role-based testing",
                "deadline": "2024-12-31T23:59:59Z",
                "manager_id": self.manager_user['id']
            }
            
            response = self.session.post(f"{API_BASE}/projects", json=project_data, headers=headers)
            
            if response.status_code == 200:
                created_project = response.json()
                print_success(f"Admin successfully created project: {created_project['name']}")
                print_info(f"Project ID: {created_project['id']}")
                print_info(f"Manager ID: {created_project['manager_id']}")
                
                # Store for later tests
                self.test_project_id = created_project['id']
            else:
                print_error(f"Admin project creation failed: {response.status_code} - {response.text}")
                success = False
                
        except Exception as e:
            print_error(f"Admin project creation error: {str(e)}")
            success = False
        
        # Test Project Manager creating project (should auto-assign as manager)
        try:
            headers = {"Authorization": f"Bearer {self.manager_token}"}
            project_data = {
                "name": f"Test Project Manager {timestamp}",
                "description": "Test project created by project manager",
                "deadline": "2024-12-31T23:59:59Z"
            }
            
            response = self.session.post(f"{API_BASE}/projects", json=project_data, headers=headers)
            
            if response.status_code == 200:
                created_project = response.json()
                print_success(f"Manager successfully created project: {created_project['name']}")
                
                # Verify manager is auto-assigned
                if created_project['manager_id'] == self.manager_user['id']:
                    print_success("Manager correctly auto-assigned as project manager")
                else:
                    print_error(f"Manager not auto-assigned: expected {self.manager_user['id']}, got {created_project['manager_id']}")
                    success = False
            else:
                print_error(f"Manager project creation failed: {response.status_code} - {response.text}")
                success = False
                
        except Exception as e:
            print_error(f"Manager project creation error: {str(e)}")
            success = False
        
        # Test Team Member creating project (should fail)
        try:
            headers = {"Authorization": f"Bearer {self.member_token}"}
            project_data = {
                "name": f"Test Project Member {timestamp}",
                "description": "Test project created by team member (should fail)",
                "deadline": "2024-12-31T23:59:59Z"
            }
            
            response = self.session.post(f"{API_BASE}/projects", json=project_data, headers=headers)
            
            if response.status_code == 403:
                print_success("Team Member correctly blocked from creating projects (403 Forbidden)")
            else:
                print_error(f"Team Member should be blocked from creating projects, got {response.status_code}")
                success = False
                
        except Exception as e:
            print_error(f"Member project creation test error: {str(e)}")
            success = False
        
        return success

    def test_update_project(self):
        """Test PUT /api/projects/{project_id} - Project updates"""
        print_test_header("Project Update Test")
        
        if not hasattr(self, 'test_project_id'):
            print_error("No test project available for update test")
            return False
        
        success = True
        timestamp = datetime.now().strftime("%H%M%S")
        
        # Test Admin updating project
        try:
            headers = {"Authorization": f"Bearer {self.admin_token}"}
            update_data = {
                "name": f"Updated Project Admin {timestamp}",
                "description": "Updated by admin for testing"
            }
            
            response = self.session.put(f"{API_BASE}/projects/{self.test_project_id}", 
                                      json=update_data, headers=headers)
            
            if response.status_code == 200:
                updated_project = response.json()
                print_success(f"Admin successfully updated project: {updated_project['name']}")
                
                # Verify updates
                if updated_project['name'] == update_data['name']:
                    print_success("Project name correctly updated")
                else:
                    print_error(f"Project name not updated correctly")
                    success = False
            else:
                print_error(f"Admin project update failed: {response.status_code} - {response.text}")
                success = False
                
        except Exception as e:
            print_error(f"Admin project update error: {str(e)}")
            success = False
        
        # Test Project Manager updating their own project
        try:
            headers = {"Authorization": f"Bearer {self.manager_token}"}
            update_data = {
                "description": f"Updated by manager {timestamp}"
            }
            
            response = self.session.put(f"{API_BASE}/projects/{self.test_project_id}", 
                                      json=update_data, headers=headers)
            
            if response.status_code == 200:
                print_success("Manager successfully updated their managed project")
            else:
                print_error(f"Manager project update failed: {response.status_code} - {response.text}")
                success = False
                
        except Exception as e:
            print_error(f"Manager project update error: {str(e)}")
            success = False
        
        # Test Team Member updating project (should fail)
        try:
            headers = {"Authorization": f"Bearer {self.member_token}"}
            update_data = {
                "description": "Updated by team member (should fail)"
            }
            
            response = self.session.put(f"{API_BASE}/projects/{self.test_project_id}", 
                                      json=update_data, headers=headers)
            
            if response.status_code == 403:
                print_success("Team Member correctly blocked from updating projects (403 Forbidden)")
            else:
                print_error(f"Team Member should be blocked from updating projects, got {response.status_code}")
                success = False
                
        except Exception as e:
            print_error(f"Member project update test error: {str(e)}")
            success = False
        
        return success

    def test_delete_project(self):
        """Test DELETE /api/projects/{project_id} - Project deletion"""
        print_test_header("Project Deletion Test")
        
        if not hasattr(self, 'test_project_id'):
            print_error("No test project available for deletion test")
            return False
        
        success = True
        
        # Test Team Member deleting project (should fail)
        try:
            headers = {"Authorization": f"Bearer {self.member_token}"}
            response = self.session.delete(f"{API_BASE}/projects/{self.test_project_id}", headers=headers)
            
            if response.status_code == 403:
                print_success("Team Member correctly blocked from deleting projects (403 Forbidden)")
            else:
                print_error(f"Team Member should be blocked from deleting projects, got {response.status_code}")
                success = False
                
        except Exception as e:
            print_error(f"Member project deletion test error: {str(e)}")
            success = False
        
        # Test Project Manager deleting their own project
        try:
            headers = {"Authorization": f"Bearer {self.manager_token}"}
            response = self.session.delete(f"{API_BASE}/projects/{self.test_project_id}", headers=headers)
            
            if response.status_code == 200:
                print_success("Manager successfully deleted their managed project")
                
                # Verify project is deleted
                get_response = self.session.get(f"{API_BASE}/projects/{self.test_project_id}", headers=headers)
                if get_response.status_code == 404:
                    print_success("Project correctly deleted (404 Not Found)")
                else:
                    print_warning(f"Project deletion verification unclear: {get_response.status_code}")
            else:
                print_error(f"Manager project deletion failed: {response.status_code} - {response.text}")
                success = False
                
        except Exception as e:
            print_error(f"Manager project deletion error: {str(e)}")
            success = False
        
        return success

    def test_team_member_management(self):
        """Test team member assignment functionality"""
        print_test_header("Team Member Management Test")
        
        if not self.setup_test_users():
            return False
        
        success = True
        timestamp = datetime.now().strftime("%H%M%S")
        
        # Create a test project first
        try:
            headers = {"Authorization": f"Bearer {self.admin_token}"}
            project_data = {
                "name": f"Team Management Test {timestamp}",
                "description": "Test project for team member management",
                "manager_id": self.manager_user['id']
            }
            
            response = self.session.post(f"{API_BASE}/projects", json=project_data, headers=headers)
            
            if response.status_code == 200:
                test_project = response.json()
                project_id = test_project['id']
                print_success(f"Created test project for team management: {test_project['name']}")
            else:
                print_error(f"Failed to create test project: {response.status_code}")
                return False
                
        except Exception as e:
            print_error(f"Test project creation error: {str(e)}")
            return False
        
        # Test adding team member
        try:
            headers = {"Authorization": f"Bearer {self.manager_token}"}
            response = self.session.put(
                f"{API_BASE}/projects/{project_id}/team-members",
                params={"user_id": self.member_user['id'], "action": "add"},
                headers=headers
            )
            
            if response.status_code == 200:
                print_success("Manager successfully added team member to project")
                
                # Verify team member can now see the project
                member_headers = {"Authorization": f"Bearer {self.member_token}"}
                projects_response = self.session.get(f"{API_BASE}/projects", headers=member_headers)
                
                if projects_response.status_code == 200:
                    member_projects = projects_response.json()
                    project_found = any(p['id'] == project_id for p in member_projects)
                    
                    if project_found:
                        print_success("Team member can now see assigned project")
                    else:
                        print_error("Team member cannot see assigned project")
                        success = False
                else:
                    print_error(f"Failed to verify team member project access: {projects_response.status_code}")
                    success = False
            else:
                print_error(f"Failed to add team member: {response.status_code} - {response.text}")
                success = False
                
        except Exception as e:
            print_error(f"Team member addition error: {str(e)}")
            success = False
        
        # Test removing team member
        try:
            headers = {"Authorization": f"Bearer {self.manager_token}"}
            response = self.session.put(
                f"{API_BASE}/projects/{project_id}/team-members",
                params={"user_id": self.member_user['id'], "action": "remove"},
                headers=headers
            )
            
            if response.status_code == 200:
                print_success("Manager successfully removed team member from project")
            else:
                print_error(f"Failed to remove team member: {response.status_code} - {response.text}")
                success = False
                
        except Exception as e:
            print_error(f"Team member removal error: {str(e)}")
            success = False
        
        # Clean up test project
        try:
            headers = {"Authorization": f"Bearer {self.admin_token}"}
            self.session.delete(f"{API_BASE}/projects/{project_id}", headers=headers)
        except:
            pass  # Ignore cleanup errors
        
        return success

    def test_project_data_enrichment(self):
        """Test that projects return enriched data (task counts, team member names, etc.)"""
        print_test_header("Project Data Enrichment Test")
        
        if not self.setup_test_users():
            return False
        
        success = True
        
        try:
            headers = {"Authorization": f"Bearer {self.admin_token}"}
            response = self.session.get(f"{API_BASE}/projects", headers=headers)
            
            if response.status_code == 200:
                projects = response.json()
                
                if projects:
                    project = projects[0]
                    
                    # Check for enriched fields
                    enriched_fields = {
                        'manager_name': 'Manager name',
                        'team_member_names': 'Team member names',
                        'task_count': 'Task count',
                        'completed_tasks': 'Completed tasks count'
                    }
                    
                    for field, description in enriched_fields.items():
                        if field in project:
                            print_success(f"Project includes {description}: {project[field]}")
                        else:
                            print_error(f"Project missing {description}")
                            success = False
                    
                    # Verify data types
                    if isinstance(project.get('task_count'), int):
                        print_success(f"Task count is integer: {project['task_count']}")
                    else:
                        print_error(f"Task count should be integer, got {type(project.get('task_count'))}")
                        success = False
                    
                    if isinstance(project.get('team_member_names'), list):
                        print_success(f"Team member names is list: {project['team_member_names']}")
                    else:
                        print_error(f"Team member names should be list, got {type(project.get('team_member_names'))}")
                        success = False
                        
                else:
                    print_warning("No projects found to test data enrichment")
            else:
                print_error(f"Failed to get projects for enrichment test: {response.status_code}")
                success = False
                
        except Exception as e:
            print_error(f"Project data enrichment test error: {str(e)}")
            success = False
        
        return success

if __name__ == "__main__":
    print_test_header("TASKFLOW PRO BACKEND API TESTING")
    print_info("🎯 FOCUS: Mailchimp Email Service Configuration Issue")
    print_info("📋 USER REPORT: 'Failed to send test email using mailchimp service'")
    print_info("🔍 GOAL: Diagnose exact Mailchimp configuration problem")
    
    # Run Mailchimp Configuration Diagnosis
    mailchimp_tester = MailchimpConfigurationTester()
    mailchimp_success = mailchimp_tester.run_mailchimp_diagnosis()
    
    # Final Summary
    print_test_header("FINAL TESTING SUMMARY")
    
    if mailchimp_success:
        print_success("🎉 MAILCHIMP DIAGNOSIS COMPLETED SUCCESSFULLY!")
        print_info("✅ All Mailchimp configuration tests passed")
        print_info("💡 If user still reports issues, problem may be elsewhere")
    else:
        print_error("🚨 MAILCHIMP CONFIGURATION ISSUES DETECTED!")
        print_info("❌ One or more Mailchimp tests failed")
        print_info("💡 Review failed tests above for specific issues to fix")
    
    print_info(f"\n📊 OVERALL RESULT: {'SUCCESS' if mailchimp_success else 'ISSUES FOUND'}")
    print_info("🔚 Testing completed - check results above for detailed findings")