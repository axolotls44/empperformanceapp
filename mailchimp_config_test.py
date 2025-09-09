#!/usr/bin/env python3
"""
Mailchimp Email Service Configuration Testing
Focus: User switched to Mailchimp but getting "Failed to send test email using mailchimp service" error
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

class MailchimpConfigTester:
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
        """Test GET /api/settings/email-service - Check current email service configuration"""
        print_test_header("Current Email Service Status Check")
        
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
                
                print_info(f"🔍 CURRENT EMAIL SERVICE ANALYSIS:")
                print_info(f"Current email provider: {current_provider}")
                print_info(f"OpenAI configured: {openai_configured}")
                print_info(f"Mailchimp configured: {mailchimp_configured}")
                print_info(f"Brevo configured: {brevo_configured}")
                
                # Check connection status
                mailchimp_connection = settings.get('mailchimp_connection_status', 'unknown')
                brevo_connection = settings.get('brevo_connection_status', 'unknown')
                
                print_info(f"Mailchimp connection: {mailchimp_connection}")
                print_info(f"Brevo connection: {brevo_connection}")
                
                # Analyze the issue based on user's problem
                print_info(f"\n🎯 ISSUE ANALYSIS:")
                
                if current_provider == "mailchimp":
                    print_warning("✅ EMAIL_SERVICE_PROVIDER is set to 'mailchimp' (as expected from user report)")
                    
                    if not mailchimp_configured:
                        print_error("❌ CRITICAL ISSUE: Mailchimp is selected but NOT CONFIGURED!")
                        print_error("   This explains the 'Failed to send test email using mailchimp service' error")
                        success = False
                    else:
                        print_success("✅ Mailchimp is configured")
                    
                    if mailchimp_connection == "not_configured":
                        print_error("❌ CRITICAL ISSUE: Mailchimp connection status is 'not_configured'")
                        print_error("   Missing MAILCHIMP_API_KEY and/or MAILCHIMP_FROM_EMAIL")
                        success = False
                    elif mailchimp_connection == "disconnected":
                        print_error("❌ CRITICAL ISSUE: Mailchimp connection failed")
                        print_error("   Invalid MAILCHIMP_API_KEY or configuration error")
                        success = False
                    elif mailchimp_connection == "connected":
                        print_success("✅ Mailchimp connection is working")
                    else:
                        print_warning(f"⚠️ Mailchimp connection status unclear: {mailchimp_connection}")
                        
                elif current_provider == "openai":
                    print_warning("⚠️ EMAIL_SERVICE_PROVIDER is still 'openai' (user may not have switched yet)")
                    print_info("   User reported switching to Mailchimp but provider is still OpenAI")
                    
                elif current_provider == "brevo":
                    print_warning("⚠️ EMAIL_SERVICE_PROVIDER is 'brevo' (not Mailchimp as expected)")
                    
                else:
                    print_error(f"❌ Unknown email service provider: {current_provider}")
                    success = False
                
                # Check what credentials are missing
                print_info(f"\n💡 CONFIGURATION REQUIREMENTS:")
                print_info("For Mailchimp to work, these environment variables are required:")
                print_info("  - EMAIL_SERVICE_PROVIDER='mailchimp'")
                print_info("  - MAILCHIMP_API_KEY='your-mailchimp-api-key'")
                print_info("  - MAILCHIMP_FROM_EMAIL='your-verified-sender-email'")
                print_info("  - MAILCHIMP_FROM_NAME='TaskFlow Pro' (optional)")
                
                return {
                    'success': success,
                    'current_provider': current_provider,
                    'mailchimp_configured': mailchimp_configured,
                    'mailchimp_connection': mailchimp_connection,
                    'settings': settings
                }
                        
            else:
                print_error(f"Failed to get email service settings: {response.status_code} - {response.text}")
                return {'success': False}
                
        except Exception as e:
            print_error(f"Email service status test error: {str(e)}")
            return {'success': False}

    def test_mailchimp_configuration_attempt(self):
        """Test configuring Mailchimp service to identify what's missing"""
        print_test_header("Mailchimp Configuration Test")
        
        if not self.admin_token:
            if not self.login_admin():
                return False
        
        success = True
        
        try:
            headers = {"Authorization": f"Bearer {self.admin_token}"}
            
            # Test switching to Mailchimp without proper credentials
            print_info("🔍 Testing Mailchimp configuration with empty credentials...")
            
            mailchimp_config = {
                "provider": "mailchimp",
                "mailchimp_api_key": "",
                "mailchimp_from_email": "",
                "mailchimp_from_name": "TaskFlow Pro"
            }
            
            response = self.session.post(f"{API_BASE}/settings/email-service", 
                                       json=mailchimp_config, headers=headers)
            
            if response.status_code == 200:
                updated_settings = response.json()
                print_success("API accepted Mailchimp configuration request")
                
                # Check if provider was switched
                if updated_settings.get('current_provider') == 'mailchimp':
                    print_warning("⚠️ Provider switched to Mailchimp despite empty credentials")
                    
                    # Check configuration status
                    if not updated_settings.get('mailchimp_configured'):
                        print_error("❌ CONFIRMED: Mailchimp not configured due to missing credentials")
                        print_error("   This is the root cause of 'Failed to send test email using mailchimp service'")
                    
                    # Check connection status
                    connection_status = updated_settings.get('mailchimp_connection_status')
                    if connection_status == "not_configured":
                        print_error("❌ CONFIRMED: Mailchimp connection status is 'not_configured'")
                        print_error("   Missing MAILCHIMP_API_KEY and MAILCHIMP_FROM_EMAIL")
                    
                else:
                    print_info(f"Provider remains: {updated_settings.get('current_provider')}")
                    
            else:
                print_error(f"Failed to configure Mailchimp: {response.status_code} - {response.text}")
                success = False
            
            # Test with valid-looking credentials (but fake)
            print_info("\n🔍 Testing Mailchimp configuration with sample credentials...")
            
            mailchimp_config_with_creds = {
                "provider": "mailchimp",
                "mailchimp_api_key": "sample-api-key-12345678901234567890123456789012-us1",
                "mailchimp_from_email": "noreply@taskflowpro.com",
                "mailchimp_from_name": "TaskFlow Pro"
            }
            
            response = self.session.post(f"{API_BASE}/settings/email-service", 
                                       json=mailchimp_config_with_creds, headers=headers)
            
            if response.status_code == 200:
                updated_settings = response.json()
                print_success("API accepted Mailchimp configuration with credentials")
                
                # Check configuration status
                if updated_settings.get('mailchimp_configured'):
                    print_success("✅ Mailchimp now shows as configured")
                else:
                    print_warning("⚠️ Mailchimp still not configured despite credentials")
                
                # Check connection status
                connection_status = updated_settings.get('mailchimp_connection_status')
                print_info(f"Connection status with sample credentials: {connection_status}")
                
                if connection_status == "connected":
                    print_success("✅ Mailchimp connection test passed")
                elif connection_status == "disconnected":
                    print_warning("⚠️ Mailchimp connection failed (expected with fake credentials)")
                elif connection_status == "not_configured":
                    print_error("❌ Still showing as not configured")
                    success = False
                    
            else:
                print_error(f"Failed to configure Mailchimp with credentials: {response.status_code} - {response.text}")
                success = False
                
        except Exception as e:
            print_error(f"Mailchimp configuration test error: {str(e)}")
            success = False
        
        return success

    def test_mailchimp_email_service_test(self):
        """Test POST /api/settings/email-service/test with Mailchimp configuration"""
        print_test_header("Mailchimp Email Service Test")
        
        if not self.admin_token:
            if not self.login_admin():
                return False
        
        success = True
        
        try:
            headers = {"Authorization": f"Bearer {self.admin_token}"}
            
            # First ensure we're using Mailchimp provider
            mailchimp_config = {
                "provider": "mailchimp",
                "mailchimp_api_key": "",
                "mailchimp_from_email": "",
                "mailchimp_from_name": "TaskFlow Pro"
            }
            
            config_response = self.session.post(f"{API_BASE}/settings/email-service", 
                                              json=mailchimp_config, headers=headers)
            
            if config_response.status_code == 200:
                print_success("Switched to Mailchimp provider for testing")
                
                # Now test the email service
                print_info(f"🔍 Testing email service with admin email: {self.admin_user['email']}")
                test_response = self.session.post(f"{API_BASE}/settings/email-service/test", headers=headers)
                
                if test_response.status_code == 200:
                    test_result = test_response.json()
                    print_success("Email service test endpoint responded successfully")
                    
                    # Analyze the test result
                    test_success = test_result.get('success', False)
                    test_message = test_result.get('message', '')
                    provider = test_result.get('provider', 'unknown')
                    
                    print_info(f"Provider used: {provider}")
                    print_info(f"Test success: {test_success}")
                    print_info(f"Test message: {test_message}")
                    
                    if not test_success:
                        print_warning("🔍 Email service test failed - analyzing error message...")
                        
                        # Check for Mailchimp-specific errors
                        message_lower = test_message.lower()
                        
                        if "failed to send test email using mailchimp service" in message_lower:
                            print_error("🎯 CONFIRMED: Exact error message from user report!")
                            print_error("   'Failed to send test email using mailchimp service'")
                            
                        if "mailchimp" in message_lower:
                            print_warning("🔍 Mailchimp-related error detected")
                            
                            if any(keyword in message_lower for keyword in ['api key', 'key', 'authentication', 'unauthorized']):
                                print_error("❌ LIKELY CAUSE: Missing or invalid MAILCHIMP_API_KEY")
                                
                            if any(keyword in message_lower for keyword in ['from email', 'sender', 'email']):
                                print_error("❌ LIKELY CAUSE: Missing or invalid MAILCHIMP_FROM_EMAIL")
                                
                            if "not initialized" in message_lower or "not configured" in message_lower:
                                print_error("❌ LIKELY CAUSE: Mailchimp client not properly initialized")
                                print_error("   This happens when MAILCHIMP_API_KEY or MAILCHIMP_FROM_EMAIL is empty")
                        
                        # Provide specific guidance
                        print_info("\n💡 SOLUTION GUIDANCE:")
                        print_info("To fix 'Failed to send test email using mailchimp service' error:")
                        print_info("1. Get a valid Mailchimp API key from https://mailchimp.com/developer/")
                        print_info("2. Set MAILCHIMP_API_KEY in backend/.env")
                        print_info("3. Set MAILCHIMP_FROM_EMAIL to a verified sender email")
                        print_info("4. Ensure EMAIL_SERVICE_PROVIDER='mailchimp' in backend/.env")
                        print_info("5. Restart the backend service")
                        
                    else:
                        print_success("✅ Email service test passed - Mailchimp is working correctly")
                        
                else:
                    print_error(f"Email service test request failed: {test_response.status_code} - {test_response.text}")
                    success = False
                    
            else:
                print_error(f"Failed to switch to Mailchimp provider: {config_response.status_code}")
                success = False
                
        except Exception as e:
            print_error(f"Mailchimp email service test error: {str(e)}")
            success = False
        
        return success

    def test_environment_variables_check(self):
        """Check backend environment variables for Mailchimp configuration"""
        print_test_header("Backend Environment Variables Check")
        
        success = True
        
        try:
            # Read backend .env file to check current configuration
            env_file_path = '/app/backend/.env'
            
            print_info(f"🔍 Checking backend environment file: {env_file_path}")
            
            if os.path.exists(env_file_path):
                with open(env_file_path, 'r') as f:
                    env_content = f.read()
                
                print_success("Backend .env file found")
                
                # Check for Mailchimp-related variables
                env_lines = env_content.split('\n')
                mailchimp_vars = {}
                
                for line in env_lines:
                    line = line.strip()
                    if line.startswith('EMAIL_SERVICE_PROVIDER'):
                        mailchimp_vars['EMAIL_SERVICE_PROVIDER'] = line.split('=', 1)[1].strip('"')
                    elif line.startswith('MAILCHIMP_API_KEY'):
                        mailchimp_vars['MAILCHIMP_API_KEY'] = line.split('=', 1)[1].strip('"')
                    elif line.startswith('MAILCHIMP_FROM_EMAIL'):
                        mailchimp_vars['MAILCHIMP_FROM_EMAIL'] = line.split('=', 1)[1].strip('"')
                    elif line.startswith('MAILCHIMP_FROM_NAME'):
                        mailchimp_vars['MAILCHIMP_FROM_NAME'] = line.split('=', 1)[1].strip('"')
                
                print_info("\n🔍 MAILCHIMP ENVIRONMENT VARIABLES:")
                
                # Check EMAIL_SERVICE_PROVIDER
                provider = mailchimp_vars.get('EMAIL_SERVICE_PROVIDER', 'NOT_SET')
                print_info(f"EMAIL_SERVICE_PROVIDER = '{provider}'")
                
                if provider == 'mailchimp':
                    print_success("✅ EMAIL_SERVICE_PROVIDER is set to 'mailchimp'")
                elif provider == 'openai':
                    print_warning("⚠️ EMAIL_SERVICE_PROVIDER is still 'openai' (user needs to change this)")
                else:
                    print_error(f"❌ EMAIL_SERVICE_PROVIDER has unexpected value: '{provider}'")
                    success = False
                
                # Check MAILCHIMP_API_KEY
                api_key = mailchimp_vars.get('MAILCHIMP_API_KEY', 'NOT_SET')
                print_info(f"MAILCHIMP_API_KEY = '{api_key}'")
                
                if not api_key or api_key == '':
                    print_error("❌ CRITICAL: MAILCHIMP_API_KEY is empty!")
                    print_error("   This is the main cause of 'Failed to send test email using mailchimp service'")
                    success = False
                elif api_key == 'NOT_SET':
                    print_error("❌ CRITICAL: MAILCHIMP_API_KEY is not set in .env file!")
                    success = False
                else:
                    print_success(f"✅ MAILCHIMP_API_KEY is set (length: {len(api_key)} characters)")
                    
                    # Validate API key format
                    if '-' in api_key and len(api_key) > 30:
                        print_success("✅ API key format looks valid (contains datacenter suffix)")
                    else:
                        print_warning("⚠️ API key format may be invalid (should be like 'key-us1')")
                
                # Check MAILCHIMP_FROM_EMAIL
                from_email = mailchimp_vars.get('MAILCHIMP_FROM_EMAIL', 'NOT_SET')
                print_info(f"MAILCHIMP_FROM_EMAIL = '{from_email}'")
                
                if not from_email or from_email == '':
                    print_error("❌ CRITICAL: MAILCHIMP_FROM_EMAIL is empty!")
                    print_error("   This is required for Mailchimp email sending")
                    success = False
                elif from_email == 'NOT_SET':
                    print_error("❌ CRITICAL: MAILCHIMP_FROM_EMAIL is not set in .env file!")
                    success = False
                else:
                    print_success(f"✅ MAILCHIMP_FROM_EMAIL is set: {from_email}")
                    
                    # Basic email validation
                    if '@' in from_email and '.' in from_email:
                        print_success("✅ Email format looks valid")
                    else:
                        print_warning("⚠️ Email format may be invalid")
                
                # Check MAILCHIMP_FROM_NAME
                from_name = mailchimp_vars.get('MAILCHIMP_FROM_NAME', 'NOT_SET')
                print_info(f"MAILCHIMP_FROM_NAME = '{from_name}'")
                
                if from_name and from_name != 'NOT_SET':
                    print_success(f"✅ MAILCHIMP_FROM_NAME is set: {from_name}")
                else:
                    print_info("ℹ️ MAILCHIMP_FROM_NAME not set (will use default 'TaskFlow Pro')")
                
                # Summary of issues
                print_info("\n🎯 CONFIGURATION ISSUE SUMMARY:")
                
                missing_vars = []
                if not mailchimp_vars.get('MAILCHIMP_API_KEY') or mailchimp_vars.get('MAILCHIMP_API_KEY') == '':
                    missing_vars.append('MAILCHIMP_API_KEY')
                if not mailchimp_vars.get('MAILCHIMP_FROM_EMAIL') or mailchimp_vars.get('MAILCHIMP_FROM_EMAIL') == '':
                    missing_vars.append('MAILCHIMP_FROM_EMAIL')
                
                if missing_vars:
                    print_error(f"❌ MISSING REQUIRED VARIABLES: {', '.join(missing_vars)}")
                    print_error("   This explains the 'Failed to send test email using mailchimp service' error")
                    
                    print_info("\n💡 TO FIX THE ISSUE:")
                    print_info("1. Get Mailchimp API key from https://mailchimp.com/developer/transactional/")
                    print_info("2. Add to backend/.env: MAILCHIMP_API_KEY='your-api-key-here'")
                    print_info("3. Add to backend/.env: MAILCHIMP_FROM_EMAIL='your-verified-email@domain.com'")
                    print_info("4. Set EMAIL_SERVICE_PROVIDER='mailchimp' in backend/.env")
                    print_info("5. Restart backend service: sudo supervisorctl restart backend")
                else:
                    print_success("✅ All required Mailchimp variables are configured")
                    
            else:
                print_error(f"Backend .env file not found: {env_file_path}")
                success = False
                
        except Exception as e:
            print_error(f"Environment variables check error: {str(e)}")
            success = False
        
        return success

    def test_mailchimp_connection_status(self):
        """Test Mailchimp connection status specifically"""
        print_test_header("Mailchimp Connection Status Test")
        
        if not self.admin_token:
            if not self.login_admin():
                return False
        
        success = True
        
        try:
            headers = {"Authorization": f"Bearer {self.admin_token}"}
            
            # Get current email service settings to check Mailchimp connection
            response = self.session.get(f"{API_BASE}/settings/email-service", headers=headers)
            
            if response.status_code == 200:
                settings = response.json()
                
                mailchimp_configured = settings.get('mailchimp_configured', False)
                mailchimp_connection = settings.get('mailchimp_connection_status', 'unknown')
                
                print_info(f"🔍 MAILCHIMP CONNECTION ANALYSIS:")
                print_info(f"Mailchimp configured: {mailchimp_configured}")
                print_info(f"Mailchimp connection status: {mailchimp_connection}")
                
                if mailchimp_connection == "not_configured":
                    print_error("❌ CONFIRMED: Mailchimp connection status is 'not_configured'")
                    print_error("   This means MAILCHIMP_API_KEY and/or MAILCHIMP_FROM_EMAIL are missing/empty")
                    print_error("   This is the root cause of 'Failed to send test email using mailchimp service'")
                    success = False
                    
                elif mailchimp_connection == "disconnected":
                    print_error("❌ Mailchimp connection failed")
                    print_error("   This could mean:")
                    print_error("   - Invalid MAILCHIMP_API_KEY")
                    print_error("   - Network connectivity issues")
                    print_error("   - Mailchimp API service issues")
                    success = False
                    
                elif mailchimp_connection == "connected":
                    print_success("✅ Mailchimp connection is working properly")
                    print_info("   If you're still getting email send errors, check:")
                    print_info("   - MAILCHIMP_FROM_EMAIL is verified in your Mailchimp account")
                    print_info("   - Your Mailchimp account has sufficient credits")
                    
                elif mailchimp_connection.startswith("error:"):
                    print_error(f"❌ Mailchimp connection error: {mailchimp_connection}")
                    error_msg = mailchimp_connection.replace("error:", "").strip()
                    
                    if "api key" in error_msg.lower():
                        print_error("   LIKELY CAUSE: Invalid or missing MAILCHIMP_API_KEY")
                    elif "unauthorized" in error_msg.lower():
                        print_error("   LIKELY CAUSE: MAILCHIMP_API_KEY is invalid or expired")
                    elif "not found" in error_msg.lower():
                        print_error("   LIKELY CAUSE: Mailchimp account or API key not found")
                    
                    success = False
                    
                else:
                    print_warning(f"⚠️ Unknown Mailchimp connection status: {mailchimp_connection}")
                
                # Provide specific guidance based on connection status
                if not success:
                    print_info("\n💡 MAILCHIMP SETUP GUIDANCE:")
                    print_info("1. Sign up for Mailchimp Transactional (formerly Mandrill)")
                    print_info("2. Get your API key from Mailchimp dashboard")
                    print_info("3. Verify your sender email address in Mailchimp")
                    print_info("4. Update backend/.env with correct credentials")
                    print_info("5. Restart backend service")
                    
            else:
                print_error(f"Failed to get email service settings: {response.status_code}")
                success = False
                
        except Exception as e:
            print_error(f"Mailchimp connection test error: {str(e)}")
            success = False
        
        return success

    def run_comprehensive_mailchimp_diagnosis(self):
        """Run all Mailchimp configuration tests"""
        print_test_header("COMPREHENSIVE MAILCHIMP CONFIGURATION DIAGNOSIS")
        print_info("User Issue: 'Failed to send test email using mailchimp service'")
        print_info("Expected Cause: Missing MAILCHIMP_API_KEY and/or MAILCHIMP_FROM_EMAIL")
        
        results = []
        
        # Test 1: Current Email Service Status
        print_info("\n" + "="*50)
        status_result = self.test_current_email_service_status()
        results.append(("Email Service Status", status_result.get('success', False) if isinstance(status_result, dict) else status_result))
        
        # Test 2: Environment Variables Check
        print_info("\n" + "="*50)
        results.append(("Environment Variables", self.test_environment_variables_check()))
        
        # Test 3: Mailchimp Connection Status
        print_info("\n" + "="*50)
        results.append(("Mailchimp Connection", self.test_mailchimp_connection_status()))
        
        # Test 4: Mailchimp Configuration Attempt
        print_info("\n" + "="*50)
        results.append(("Mailchimp Configuration", self.test_mailchimp_configuration_attempt()))
        
        # Test 5: Mailchimp Email Service Test
        print_info("\n" + "="*50)
        results.append(("Mailchimp Email Test", self.test_mailchimp_email_service_test()))
        
        # Final Summary
        print_test_header("MAILCHIMP DIAGNOSIS SUMMARY")
        
        passed_tests = 0
        total_tests = len(results)
        
        for test_name, result in results:
            if result:
                print_success(f"✅ {test_name}: PASSED")
                passed_tests += 1
            else:
                print_error(f"❌ {test_name}: FAILED")
        
        print_info(f"\nDiagnosis Results: {passed_tests}/{total_tests} tests passed")
        
        # Final diagnosis
        if passed_tests < total_tests:
            print_error("\n🎯 MAILCHIMP CONFIGURATION ISSUES CONFIRMED")
            print_error("Root Cause: Missing or invalid Mailchimp credentials")
            print_error("User Error: 'Failed to send test email using mailchimp service'")
            
            print_info("\n💡 IMMEDIATE SOLUTION:")
            print_info("1. Obtain valid Mailchimp Transactional API key")
            print_info("2. Set MAILCHIMP_API_KEY in backend/.env")
            print_info("3. Set MAILCHIMP_FROM_EMAIL in backend/.env")
            print_info("4. Ensure EMAIL_SERVICE_PROVIDER='mailchimp'")
            print_info("5. Restart backend: sudo supervisorctl restart backend")
            
        else:
            print_success("\n🎉 All Mailchimp tests passed!")
            print_info("If user is still experiencing issues, check:")
            print_info("- Mailchimp account status and credits")
            print_info("- Sender email verification in Mailchimp")
            print_info("- Network connectivity to Mailchimp API")
        
        return passed_tests == total_tests


def main():
    """Main function to run Mailchimp configuration diagnosis"""
    print_test_header("MAILCHIMP EMAIL SERVICE CONFIGURATION TESTING")
    print_info("Diagnosing: 'Failed to send test email using mailchimp service' error")
    
    tester = MailchimpConfigTester()
    success = tester.run_comprehensive_mailchimp_diagnosis()
    
    if success:
        print_success("\n🎉 Mailchimp diagnosis completed successfully!")
        sys.exit(0)
    else:
        print_error("\n❌ Mailchimp configuration issues found - see details above")
        sys.exit(1)


if __name__ == "__main__":
    main()