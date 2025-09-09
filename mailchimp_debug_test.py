#!/usr/bin/env python3
"""
Mailchimp Email Service Debug Testing Suite
Focus: Debug user's "Failed to send test email using mailchimp service" error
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
    print(f"\n{Colors.BLUE}{Colors.BOLD}{'='*70}{Colors.ENDC}")
    print(f"{Colors.BLUE}{Colors.BOLD}🔍 {test_name}{Colors.ENDC}")
    print(f"{Colors.BLUE}{Colors.BOLD}{'='*70}{Colors.ENDC}")

def print_success(message):
    print(f"{Colors.GREEN}✅ {message}{Colors.ENDC}")

def print_error(message):
    print(f"{Colors.RED}❌ {message}{Colors.ENDC}")

def print_warning(message):
    print(f"{Colors.YELLOW}⚠️  {message}{Colors.ENDC}")

def print_info(message):
    print(f"{Colors.BLUE}ℹ️  {message}{Colors.ENDC}")

def print_critical(message):
    print(f"{Colors.RED}{Colors.BOLD}🚨 CRITICAL: {message}{Colors.ENDC}")

class MailchimpDebugTester:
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

    def test_current_email_service_status(self):
        """Test GET /api/settings/email-service - Check current Mailchimp configuration"""
        print_test_header("STEP 1: Current Email Service Configuration Status")
        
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
                mailchimp_configured = settings.get('mailchimp_configured', False)
                mailchimp_connection_status = settings.get('mailchimp_connection_status', 'unknown')
                openai_configured = settings.get('openai_configured', False)
                brevo_configured = settings.get('brevo_configured', False)
                
                print_info(f"📊 EMAIL SERVICE STATUS:")
                print_info(f"   Current Provider: {current_provider}")
                print_info(f"   Mailchimp Configured: {mailchimp_configured}")
                print_info(f"   Mailchimp Connection: {mailchimp_connection_status}")
                print_info(f"   OpenAI Configured: {openai_configured}")
                print_info(f"   Brevo Configured: {brevo_configured}")
                
                # Analyze the configuration issue
                if current_provider == 'mailchimp':
                    print_success("✅ Email service provider is set to 'mailchimp'")
                    
                    if mailchimp_configured:
                        print_success("✅ Mailchimp is marked as configured")
                    else:
                        print_critical("Mailchimp is NOT configured despite being selected as provider!")
                        print_warning("🔍 ROOT CAUSE IDENTIFIED: Missing Mailchimp credentials")
                        success = False
                    
                    if mailchimp_connection_status == 'connected':
                        print_success("✅ Mailchimp connection is working")
                    elif mailchimp_connection_status == 'not_configured':
                        print_critical("Mailchimp connection status: 'not_configured'")
                        print_warning("🔍 This confirms missing API key and/or from email")
                        success = False
                    else:
                        print_error(f"❌ Mailchimp connection issue: {mailchimp_connection_status}")
                        success = False
                        
                else:
                    print_warning(f"⚠️ Current provider is '{current_provider}', not 'mailchimp'")
                    print_info("💡 User may need to switch to Mailchimp provider")
                
                # Check for alternative providers
                if openai_configured:
                    print_info("📧 OpenAI email service is available as fallback")
                if brevo_configured:
                    print_info("📧 Brevo email service is available as fallback")
                    
            else:
                print_error(f"Failed to get email service settings: {response.status_code} - {response.text}")
                success = False
                
        except Exception as e:
            print_error(f"Email service status test error: {str(e)}")
            success = False
        
        return success

    def test_mailchimp_test_endpoint(self):
        """Test POST /api/settings/email-service/test - Reproduce exact user error"""
        print_test_header("STEP 2: Mailchimp Email Service Test - Reproduce User Error")
        
        if not self.admin_token:
            if not self.login_admin():
                return False
        
        success = True
        
        try:
            headers = {"Authorization": f"Bearer {self.admin_token}"}
            
            print_info(f"🧪 Testing email service with admin email: {self.admin_user['email']}")
            print_info("🎯 Expected error: 'Failed to send test email using mailchimp service'")
            
            response = self.session.post(f"{API_BASE}/settings/email-service/test", headers=headers)
            
            if response.status_code == 200:
                test_result = response.json()
                print_success("Email service test endpoint responded successfully")
                
                # Check test result structure
                test_success = test_result.get('success', False)
                test_message = test_result.get('message', '')
                provider = test_result.get('provider', 'unknown')
                
                print_info(f"📊 TEST RESULTS:")
                print_info(f"   Provider: {provider}")
                print_info(f"   Success: {test_success}")
                print_info(f"   Message: {test_message}")
                
                # Check if we reproduced the exact user error
                if not test_success and 'Failed to send test email using mailchimp service' in test_message:
                    print_critical("🎯 EXACT USER ERROR REPRODUCED!")
                    print_warning("✅ Successfully reproduced: 'Failed to send test email using mailchimp service'")
                    print_info("🔍 This confirms the Mailchimp configuration issue")
                elif not test_success:
                    print_warning(f"⚠️ Email test failed but with different message: {test_message}")
                    print_info("🔍 This may indicate a different configuration issue")
                else:
                    print_success("✅ Email service test passed - Mailchimp is working correctly")
                    print_info("💡 User's issue may have been resolved or is intermittent")
                    
            else:
                print_error(f"Email service test request failed: {response.status_code} - {response.text}")
                success = False
                
        except Exception as e:
            print_error(f"Mailchimp test endpoint error: {str(e)}")
            success = False
        
        return success

    def test_direct_mailchimp_reminder(self):
        """Test direct email notification via task reminder to capture Mailchimp API errors"""
        print_test_header("STEP 3: Direct Mailchimp Email Test via Task Reminder")
        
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
                    print_success(f"Found test task: {test_task['title']}")
                    
                    # Send email reminder to test Mailchimp directly
                    reminder_data = {
                        "message": "Testing Mailchimp email delivery - Debug user's configuration issue",
                        "send_email": True,
                        "send_whatsapp": False
                    }
                    
                    print_info(f"🧪 Sending email reminder to test Mailchimp API...")
                    response = self.session.post(f"{API_BASE}/tasks/{task_id}/reminders", 
                                               json=reminder_data, headers=headers)
                    
                    if response.status_code == 200:
                        reminder_result = response.json()
                        print_success("Reminder API call successful (200 OK)")
                        
                        # Analyze email sending status
                        email_sent = reminder_result.get('email_sent', False)
                        whatsapp_sent = reminder_result.get('whatsapp_sent', False)
                        
                        print_info(f"📊 NOTIFICATION RESULTS:")
                        print_info(f"   Email Sent: {email_sent}")
                        print_info(f"   WhatsApp Sent: {whatsapp_sent}")
                        
                        if not email_sent:
                            print_critical("EMAIL DELIVERY FAILED!")
                            print_warning("🔍 API returns 200 OK but email_sent=false")
                            print_warning("🎯 This confirms Mailchimp configuration issue")
                            print_info("💡 Root cause: Missing MAILCHIMP_API_KEY or MAILCHIMP_FROM_EMAIL")
                        else:
                            print_success("✅ Email notification sent successfully via Mailchimp")
                            
                        # Check reminder structure
                        required_fields = ['id', 'task_id', 'message', 'sent_by', 'sent_to', 'email_sent', 'whatsapp_sent', 'sent_at']
                        for field in required_fields:
                            if field in reminder_result:
                                print_success(f"✅ Reminder includes {field}: {reminder_result[field]}")
                            else:
                                print_error(f"❌ Reminder missing field: {field}")
                                success = False
                            
                    else:
                        print_error(f"Failed to send reminder: {response.status_code} - {response.text}")
                        success = False
                        
                else:
                    print_warning("No tasks found to test Mailchimp email notification")
                    
            else:
                print_error(f"Failed to get tasks: {tasks_response.status_code}")
                success = False
                
        except Exception as e:
            print_error(f"Direct Mailchimp reminder test error: {str(e)}")
            success = False
        
        return success

    def test_backend_environment_variables(self):
        """Analyze backend environment variables for Mailchimp configuration"""
        print_test_header("STEP 4: Backend Environment Variables Analysis")
        
        print_info("🔍 Analyzing backend/.env file for Mailchimp configuration...")
        
        success = True
        
        try:
            # Read backend .env file
            env_file_path = '/app/backend/.env'
            
            if os.path.exists(env_file_path):
                print_success(f"Found backend .env file: {env_file_path}")
                
                with open(env_file_path, 'r') as f:
                    env_content = f.read()
                
                # Check for Mailchimp configuration
                mailchimp_vars = {
                    'EMAIL_SERVICE_PROVIDER': None,
                    'MAILCHIMP_API_KEY': None,
                    'MAILCHIMP_FROM_EMAIL': None,
                    'MAILCHIMP_FROM_NAME': None
                }
                
                for line in env_content.split('\n'):
                    line = line.strip()
                    if '=' in line and not line.startswith('#'):
                        key, value = line.split('=', 1)
                        key = key.strip()
                        value = value.strip().strip('"\'')
                        
                        if key in mailchimp_vars:
                            mailchimp_vars[key] = value
                
                print_info("📊 MAILCHIMP ENVIRONMENT VARIABLES:")
                
                # Analyze each variable
                provider = mailchimp_vars.get('EMAIL_SERVICE_PROVIDER', '')
                api_key = mailchimp_vars.get('MAILCHIMP_API_KEY', '')
                from_email = mailchimp_vars.get('MAILCHIMP_FROM_EMAIL', '')
                from_name = mailchimp_vars.get('MAILCHIMP_FROM_NAME', '')
                
                print_info(f"   EMAIL_SERVICE_PROVIDER: '{provider}'")
                print_info(f"   MAILCHIMP_API_KEY: '{api_key}'")
                print_info(f"   MAILCHIMP_FROM_EMAIL: '{from_email}'")
                print_info(f"   MAILCHIMP_FROM_NAME: '{from_name}'")
                
                # Identify configuration issues
                issues_found = []
                
                if provider != 'mailchimp':
                    issues_found.append(f"EMAIL_SERVICE_PROVIDER is '{provider}', should be 'mailchimp'")
                    print_critical(f"Provider mismatch: Expected 'mailchimp', found '{provider}'")
                
                if not api_key:
                    issues_found.append("MAILCHIMP_API_KEY is empty")
                    print_critical("MAILCHIMP_API_KEY is empty or missing")
                elif not api_key.startswith('md-'):
                    print_warning(f"⚠️ API key format unusual (should start with 'md-'): {api_key[:10]}...")
                
                if not from_email:
                    issues_found.append("MAILCHIMP_FROM_EMAIL is empty")
                    print_critical("MAILCHIMP_FROM_EMAIL is empty or missing")
                elif '@' not in from_email:
                    print_warning(f"⚠️ FROM_EMAIL format invalid: {from_email}")
                
                if not from_name:
                    print_warning("MAILCHIMP_FROM_NAME is empty (optional but recommended)")
                
                # Summary of issues
                if issues_found:
                    print_critical("🚨 CONFIGURATION ISSUES IDENTIFIED:")
                    for i, issue in enumerate(issues_found, 1):
                        print_error(f"   {i}. {issue}")
                    
                    print_info("\n💡 SOLUTION STEPS:")
                    print_info("   1. Get Mailchimp Transactional API key from:")
                    print_info("      https://mailchimp.com/developer/transactional/")
                    print_info("   2. Set MAILCHIMP_API_KEY='your-api-key' in backend/.env")
                    print_info("   3. Set MAILCHIMP_FROM_EMAIL='verified-email@domain.com' in backend/.env")
                    print_info("   4. Set EMAIL_SERVICE_PROVIDER='mailchimp' in backend/.env")
                    print_info("   5. Restart backend: sudo supervisorctl restart backend")
                    
                    success = False
                else:
                    print_success("✅ All Mailchimp environment variables are properly configured")
                    print_info("💡 Configuration looks correct - issue may be with API key validity or email verification")
                
            else:
                print_error(f"Backend .env file not found: {env_file_path}")
                success = False
                
        except Exception as e:
            print_error(f"Environment variables analysis error: {str(e)}")
            success = False
        
        return success

    def test_mailchimp_connection_diagnosis(self):
        """Test Mailchimp connection and provide detailed diagnosis"""
        print_test_header("STEP 5: Mailchimp Connection Diagnosis")
        
        if not self.admin_token:
            if not self.login_admin():
                return False
        
        success = True
        
        try:
            headers = {"Authorization": f"Bearer {self.admin_token}"}
            
            # Get current email service settings for detailed analysis
            response = self.session.get(f"{API_BASE}/settings/email-service", headers=headers)
            
            if response.status_code == 200:
                settings = response.json()
                
                current_provider = settings.get('current_provider', 'unknown')
                mailchimp_configured = settings.get('mailchimp_configured', False)
                mailchimp_connection_status = settings.get('mailchimp_connection_status', 'unknown')
                
                print_info("🔍 DETAILED MAILCHIMP DIAGNOSIS:")
                
                # Diagnosis based on connection status
                if mailchimp_connection_status == 'not_configured':
                    print_critical("Connection Status: NOT CONFIGURED")
                    print_warning("🔍 This means MAILCHIMP_API_KEY and/or MAILCHIMP_FROM_EMAIL are missing")
                    print_info("💡 The Mailchimp service cannot initialize without these credentials")
                    
                elif mailchimp_connection_status == 'disconnected':
                    print_critical("Connection Status: DISCONNECTED")
                    print_warning("🔍 API key is present but connection test failed")
                    print_info("💡 Possible causes:")
                    print_info("   - Invalid API key")
                    print_info("   - API key doesn't have transactional email permissions")
                    print_info("   - Network connectivity issues")
                    print_info("   - Mailchimp service temporarily unavailable")
                    
                elif mailchimp_connection_status == 'connected':
                    print_success("Connection Status: CONNECTED")
                    print_info("✅ Mailchimp API connection is working")
                    print_info("🔍 If emails still fail, check:")
                    print_info("   - From email verification in Mailchimp account")
                    print_info("   - Account limits or restrictions")
                    
                elif 'error' in mailchimp_connection_status:
                    print_critical(f"Connection Status: ERROR - {mailchimp_connection_status}")
                    print_warning("🔍 Specific error occurred during connection test")
                    
                else:
                    print_warning(f"Connection Status: UNKNOWN - {mailchimp_connection_status}")
                
                # Provider analysis
                if current_provider == 'mailchimp':
                    print_success("✅ Email service provider is correctly set to 'mailchimp'")
                else:
                    print_warning(f"⚠️ Email service provider is '{current_provider}', not 'mailchimp'")
                    print_info("💡 User may need to switch provider to 'mailchimp' in settings")
                
                # Configuration analysis
                if mailchimp_configured:
                    print_success("✅ Mailchimp is marked as configured in runtime")
                else:
                    print_critical("❌ Mailchimp is NOT configured in runtime")
                    print_warning("🔍 This confirms missing credentials issue")
                
                # Provide specific recommendations
                print_info("\n🎯 SPECIFIC RECOMMENDATIONS:")
                
                if mailchimp_connection_status == 'not_configured':
                    print_info("1. 🔑 IMMEDIATE ACTION: Add Mailchimp credentials to backend/.env")
                    print_info("2. 📧 Get API key from Mailchimp Transactional (Mandrill)")
                    print_info("3. ✉️ Ensure from email is verified in Mailchimp account")
                    print_info("4. 🔄 Restart backend service after configuration")
                    
                elif current_provider != 'mailchimp':
                    print_info("1. 🔄 Switch email provider to 'mailchimp' via admin settings")
                    print_info("2. 🧪 Test email service after switching")
                    
                else:
                    print_info("1. 🔍 Check Mailchimp account status and limits")
                    print_info("2. ✉️ Verify from email domain in Mailchimp")
                    print_info("3. 🔑 Regenerate API key if connection issues persist")
                
            else:
                print_error(f"Failed to get settings for diagnosis: {response.status_code}")
                success = False
                
        except Exception as e:
            print_error(f"Mailchimp connection diagnosis error: {str(e)}")
            success = False
        
        return success

    def run_comprehensive_mailchimp_debug(self):
        """Run comprehensive Mailchimp debugging suite"""
        print_test_header("🔍 MAILCHIMP EMAIL SERVICE DEBUG SUITE")
        print_info("Debugging user's 'Failed to send test email using mailchimp service' error")
        print_info("Expected issue: Missing MAILCHIMP_API_KEY and MAILCHIMP_FROM_EMAIL")
        
        results = []
        
        # Step 1: Current Email Service Status
        results.append(("Current Email Service Status", self.test_current_email_service_status()))
        
        # Step 2: Mailchimp Test Endpoint
        results.append(("Mailchimp Test Endpoint", self.test_mailchimp_test_endpoint()))
        
        # Step 3: Direct Mailchimp Reminder
        results.append(("Direct Mailchimp Email Test", self.test_direct_mailchimp_reminder()))
        
        # Step 4: Backend Environment Variables
        results.append(("Backend Environment Analysis", self.test_backend_environment_variables()))
        
        # Step 5: Mailchimp Connection Diagnosis
        results.append(("Mailchimp Connection Diagnosis", self.test_mailchimp_connection_diagnosis()))
        
        # Summary
        print_test_header("🎯 MAILCHIMP DEBUG SUMMARY")
        
        passed_tests = 0
        total_tests = len(results)
        
        for test_name, result in results:
            if result:
                print_success(f"✅ {test_name}: PASSED")
                passed_tests += 1
            else:
                print_error(f"❌ {test_name}: FAILED")
        
        print_info(f"\nDebug Results: {passed_tests}/{total_tests} tests passed")
        
        # Final diagnosis
        print_test_header("🚨 FINAL DIAGNOSIS & SOLUTION")
        
        if passed_tests < total_tests:
            print_critical("MAILCHIMP CONFIGURATION ISSUE CONFIRMED!")
            print_warning("🔍 Root Cause: Missing Mailchimp credentials in backend/.env")
            print_info("\n📋 EXACT SOLUTION:")
            print_info("1. Obtain Mailchimp Transactional API key:")
            print_info("   - Go to https://mailchimp.com/developer/transactional/")
            print_info("   - Create account and get API key (starts with 'md-')")
            print_info("2. Update backend/.env file:")
            print_info("   EMAIL_SERVICE_PROVIDER='mailchimp'")
            print_info("   MAILCHIMP_API_KEY='your-mailchimp-api-key'")
            print_info("   MAILCHIMP_FROM_EMAIL='verified-email@yourdomain.com'")
            print_info("   MAILCHIMP_FROM_NAME='TaskFlow Pro'")
            print_info("3. Restart backend service:")
            print_info("   sudo supervisorctl restart backend")
            print_info("4. Test email service via admin settings")
        else:
            print_success("🎉 All Mailchimp debug tests passed!")
            print_info("💡 Mailchimp configuration appears correct")
            print_info("🔍 If user still reports issues, check:")
            print_info("   - Mailchimp account status and limits")
            print_info("   - From email domain verification")
            print_info("   - API key permissions")
        
        return passed_tests == total_tests


def main():
    """Main function to run Mailchimp debug tests"""
    print_test_header("🚀 STARTING MAILCHIMP EMAIL SERVICE DEBUG")
    print_info("Target Issue: 'Failed to send test email using mailchimp service'")
    print_info("Expected Root Cause: Missing MAILCHIMP_API_KEY and MAILCHIMP_FROM_EMAIL")
    
    tester = MailchimpDebugTester()
    
    try:
        success = tester.run_comprehensive_mailchimp_debug()
        
        if success:
            print_success("\n🎉 Mailchimp debug testing completed successfully!")
            sys.exit(0)
        else:
            print_error("\n❌ Mailchimp configuration issues found - see diagnosis above")
            sys.exit(1)
            
    except KeyboardInterrupt:
        print_warning("\n⚠️ Testing interrupted by user")
        sys.exit(1)
    except Exception as e:
        print_error(f"\n💥 Unexpected error during testing: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()