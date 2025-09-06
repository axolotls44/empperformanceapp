#!/usr/bin/env python3
"""
Brevo API Connection Debug Test Suite
Focus: Debug the specific Brevo connection issue reported by user
"""

import requests
import json
import sys
import os
from datetime import datetime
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
    print(f"{Colors.BLUE}{Colors.BOLD}🔍 DEBUG: {test_name}{Colors.ENDC}")
    print(f"{Colors.BLUE}{Colors.BOLD}{'='*70}{Colors.ENDC}")

def print_success(message):
    print(f"{Colors.GREEN}✅ {message}{Colors.ENDC}")

def print_error(message):
    print(f"{Colors.RED}❌ {message}{Colors.ENDC}")

def print_warning(message):
    print(f"{Colors.YELLOW}⚠️  {message}{Colors.ENDC}")

def print_info(message):
    print(f"{Colors.BLUE}ℹ️  {message}{Colors.ENDC}")

def print_debug(message):
    print(f"{Colors.YELLOW}🐛 DEBUG: {message}{Colors.ENDC}")

class BrevoConnectionDebugger:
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
                print_success(f"Admin login successful - User: {self.admin_user['username']} ({self.admin_user['role']})")
                return True
            else:
                print_error(f"Admin login failed: {response.status_code} - {response.text}")
                return False
        except Exception as e:
            print_error(f"Admin login error: {str(e)}")
            return False

    def debug_current_brevo_status(self):
        """Debug Step 1: Check current Brevo connection status"""
        print_test_header("Current Brevo Connection Status")
        
        if not self.login_admin():
            return False
        
        try:
            headers = {"Authorization": f"Bearer {self.admin_token}"}
            response = self.session.get(f"{API_BASE}/settings/email-service", headers=headers)
            
            if response.status_code == 200:
                settings = response.json()
                print_success("Successfully retrieved email service settings")
                
                # Debug current configuration
                print_debug(f"Current provider: {settings.get('current_provider')}")
                print_debug(f"Brevo configured: {settings.get('brevo_configured')}")
                print_debug(f"Brevo connection status: {settings.get('brevo_connection_status')}")
                print_debug(f"Mailchimp configured: {settings.get('mailchimp_configured')}")
                print_debug(f"OpenAI configured: {settings.get('openai_configured')}")
                
                # Check if Brevo is showing as "not connected"
                brevo_status = settings.get('brevo_connection_status')
                if brevo_status == "not_configured":
                    print_error("❌ ISSUE FOUND: Brevo shows as 'not_configured' - API key or email missing")
                elif brevo_status == "disconnected":
                    print_error("❌ ISSUE FOUND: Brevo shows as 'disconnected' - API key invalid or connection failed")
                elif brevo_status and "error" in brevo_status:
                    print_error(f"❌ ISSUE FOUND: Brevo connection error - {brevo_status}")
                elif brevo_status == "connected":
                    print_success("✅ Brevo shows as connected - issue may be elsewhere")
                else:
                    print_warning(f"⚠️ Unexpected Brevo status: {brevo_status}")
                
                return settings
            else:
                print_error(f"Failed to get email service settings: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            print_error(f"Error checking Brevo status: {str(e)}")
            return None

    def debug_environment_variables(self):
        """Debug Step 2: Check if environment variables are properly loaded"""
        print_test_header("Environment Variables Check")
        
        # Check backend environment file
        try:
            with open('/app/backend/.env', 'r') as f:
                env_content = f.read()
                
            print_debug("Backend .env file contents:")
            for line in env_content.split('\n'):
                if 'BREVO' in line:
                    if '=' in line:
                        key, value = line.split('=', 1)
                        # Mask the actual API key for security
                        if 'API_KEY' in key and value and value != '""':
                            masked_value = value[:10] + "..." + value[-5:] if len(value) > 15 else "***"
                            print_debug(f"  {key}={masked_value}")
                        else:
                            print_debug(f"  {line}")
                    else:
                        print_debug(f"  {line}")
            
            # Check specific variables
            brevo_api_key = None
            brevo_from_email = None
            brevo_from_name = None
            
            for line in env_content.split('\n'):
                if line.startswith('BREVO_API_KEY='):
                    brevo_api_key = line.split('=', 1)[1].strip('"')
                elif line.startswith('BREVO_FROM_EMAIL='):
                    brevo_from_email = line.split('=', 1)[1].strip('"')
                elif line.startswith('BREVO_FROM_NAME='):
                    brevo_from_name = line.split('=', 1)[1].strip('"')
            
            # Analyze configuration
            if not brevo_api_key or brevo_api_key == "":
                print_error("❌ ISSUE FOUND: BREVO_API_KEY is empty or missing")
            else:
                print_success(f"✅ BREVO_API_KEY is set (length: {len(brevo_api_key)})")
                
                # Check API key format
                if brevo_api_key.startswith('xkeysib-'):
                    print_success("✅ API key has correct Brevo format (starts with 'xkeysib-')")
                else:
                    print_warning(f"⚠️ API key format unusual - should start with 'xkeysib-', got: {brevo_api_key[:10]}...")
            
            if not brevo_from_email or brevo_from_email == "":
                print_error("❌ ISSUE FOUND: BREVO_FROM_EMAIL is empty or missing")
            else:
                print_success(f"✅ BREVO_FROM_EMAIL is set: {brevo_from_email}")
            
            if not brevo_from_name or brevo_from_name == "":
                print_warning("⚠️ BREVO_FROM_NAME is empty (will use default)")
            else:
                print_success(f"✅ BREVO_FROM_NAME is set: {brevo_from_name}")
            
            return {
                'api_key': brevo_api_key,
                'from_email': brevo_from_email,
                'from_name': brevo_from_name
            }
            
        except Exception as e:
            print_error(f"Error reading backend .env file: {str(e)}")
            return None

    def debug_service_initialization(self):
        """Debug Step 3: Test if Brevo service is properly initialized"""
        print_test_header("Brevo Service Initialization Test")
        
        env_vars = self.debug_environment_variables()
        if not env_vars:
            return False
        
        # Check if we have the minimum required configuration
        if not env_vars['api_key'] or not env_vars['from_email']:
            print_error("❌ Cannot test service initialization - missing API key or from email")
            return False
        
        print_info("Environment variables look good, service should be initialized")
        
        # Test by trying to configure Brevo through the API
        try:
            if not self.admin_token:
                if not self.login_admin():
                    return False
            
            headers = {"Authorization": f"Bearer {self.admin_token}"}
            
            # Configure Brevo with the actual environment variables
            brevo_config = {
                "provider": "brevo",
                "brevo_api_key": env_vars['api_key'],
                "brevo_from_email": env_vars['from_email'],
                "brevo_from_name": env_vars['from_name'] or "TaskFlow Pro"
            }
            
            print_debug("Attempting to configure Brevo service...")
            response = self.session.post(f"{API_BASE}/settings/email-service", 
                                       json=brevo_config, headers=headers)
            
            if response.status_code == 200:
                updated_settings = response.json()
                print_success("✅ Brevo service configuration accepted")
                
                # Check the updated status
                brevo_status = updated_settings.get('brevo_connection_status')
                print_debug(f"Updated Brevo connection status: {brevo_status}")
                
                if brevo_status == "connected":
                    print_success("🎉 SUCCESS: Brevo service is now connected!")
                    return True
                elif brevo_status == "disconnected":
                    print_error("❌ ISSUE: Brevo service configured but connection test failed")
                elif "error" in str(brevo_status):
                    print_error(f"❌ ISSUE: Brevo connection error - {brevo_status}")
                else:
                    print_warning(f"⚠️ Unexpected status after configuration: {brevo_status}")
                
                return False
            else:
                print_error(f"Failed to configure Brevo service: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            print_error(f"Error testing service initialization: {str(e)}")
            return False

    def debug_api_key_validation(self):
        """Debug Step 4: Test API key format and basic validation"""
        print_test_header("Brevo API Key Validation")
        
        env_vars = self.debug_environment_variables()
        if not env_vars or not env_vars['api_key']:
            print_error("❌ Cannot validate API key - not found in environment")
            return False
        
        api_key = env_vars['api_key']
        
        # Basic format validation
        print_debug(f"API Key length: {len(api_key)}")
        print_debug(f"API Key prefix: {api_key[:10]}...")
        print_debug(f"API Key suffix: ...{api_key[-5:]}")
        
        # Check format
        if not api_key.startswith('xkeysib-'):
            print_error("❌ INVALID FORMAT: Brevo API keys should start with 'xkeysib-'")
            return False
        
        if len(api_key) < 20:
            print_error("❌ INVALID LENGTH: Brevo API key seems too short")
            return False
        
        print_success("✅ API key format appears valid")
        
        # Test the API key directly (if possible)
        try:
            # We can't directly test Brevo API from here without importing the SDK
            # But we can test through our backend
            print_info("Testing API key through backend service...")
            
            if not self.admin_token:
                if not self.login_admin():
                    return False
            
            headers = {"Authorization": f"Bearer {self.admin_token}"}
            
            # Test the email service
            response = self.session.post(f"{API_BASE}/settings/email-service/test", headers=headers)
            
            if response.status_code == 200:
                test_result = response.json()
                print_debug(f"Email service test result: {test_result}")
                
                if test_result.get('success'):
                    print_success("✅ API key validation successful - test email sent")
                    return True
                else:
                    print_error(f"❌ API key validation failed: {test_result.get('message')}")
                    return False
            else:
                print_error(f"Failed to test API key: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            print_error(f"Error validating API key: {str(e)}")
            return False

    def debug_manual_connection_test(self):
        """Debug Step 5: Perform manual connection test"""
        print_test_header("Manual Brevo Connection Test")
        
        if not self.admin_token:
            if not self.login_admin():
                return False
        
        try:
            headers = {"Authorization": f"Bearer {self.admin_token}"}
            
            # First ensure Brevo is configured
            env_vars = self.debug_environment_variables()
            if env_vars and env_vars['api_key'] and env_vars['from_email']:
                brevo_config = {
                    "provider": "brevo",
                    "brevo_api_key": env_vars['api_key'],
                    "brevo_from_email": env_vars['from_email'],
                    "brevo_from_name": env_vars['from_name'] or "TaskFlow Pro"
                }
                
                print_debug("Configuring Brevo for connection test...")
                config_response = self.session.post(f"{API_BASE}/settings/email-service", 
                                                  json=brevo_config, headers=headers)
                
                if config_response.status_code != 200:
                    print_error(f"Failed to configure Brevo: {config_response.status_code}")
                    return False
            
            # Now test the connection
            print_debug("Performing connection test...")
            response = self.session.post(f"{API_BASE}/settings/email-service/test", headers=headers)
            
            if response.status_code == 200:
                test_result = response.json()
                print_debug(f"Connection test response: {json.dumps(test_result, indent=2)}")
                
                if test_result.get('success'):
                    print_success("🎉 SUCCESS: Manual connection test passed!")
                    print_success(f"✅ Provider: {test_result.get('provider')}")
                    print_success(f"✅ Message: {test_result.get('message')}")
                    return True
                else:
                    print_error("❌ FAILURE: Manual connection test failed")
                    print_error(f"❌ Error: {test_result.get('message')}")
                    
                    # Try to get more details
                    if 'provider' in test_result:
                        print_debug(f"Provider used: {test_result['provider']}")
                    
                    return False
            else:
                print_error(f"Connection test request failed: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            print_error(f"Error in manual connection test: {str(e)}")
            return False

    def debug_error_logging(self):
        """Debug Step 6: Check for detailed error messages"""
        print_test_header("Error Logging and Detailed Diagnostics")
        
        # Check current status one more time with detailed analysis
        current_status = self.debug_current_brevo_status()
        if not current_status:
            return False
        
        brevo_status = current_status.get('brevo_connection_status')
        
        print_debug("Analyzing connection status in detail...")
        
        if brevo_status == "not_configured":
            print_error("🔍 ROOT CAUSE: Brevo is not configured")
            print_info("💡 SOLUTION: Set BREVO_API_KEY and BREVO_FROM_EMAIL in backend/.env")
            
        elif brevo_status == "disconnected":
            print_error("🔍 ROOT CAUSE: Brevo is configured but connection test failed")
            print_info("💡 POSSIBLE CAUSES:")
            print_info("   - Invalid API key")
            print_info("   - Network connectivity issues")
            print_info("   - Brevo service temporarily unavailable")
            print_info("   - API key permissions insufficient")
            
        elif brevo_status and "error" in str(brevo_status):
            print_error(f"🔍 ROOT CAUSE: Specific error - {brevo_status}")
            
            # Parse common error patterns
            if "401" in brevo_status or "unauthorized" in brevo_status.lower():
                print_info("💡 SOLUTION: Check API key - likely invalid or expired")
            elif "403" in brevo_status or "forbidden" in brevo_status.lower():
                print_info("💡 SOLUTION: Check API key permissions - may need transactional email access")
            elif "timeout" in brevo_status.lower():
                print_info("💡 SOLUTION: Network timeout - check connectivity or try again")
            else:
                print_info("💡 SOLUTION: Check Brevo API documentation for this specific error")
                
        elif brevo_status == "connected":
            print_success("🔍 STATUS: Brevo appears to be connected")
            print_info("💡 NOTE: If user still sees 'not connected', check frontend display logic")
            
        else:
            print_warning(f"🔍 UNKNOWN STATUS: {brevo_status}")
            print_info("💡 SOLUTION: This may be a new error condition - check backend logs")
        
        return True

    def run_comprehensive_debug(self):
        """Run all debug steps in sequence"""
        print(f"{Colors.BOLD}{Colors.BLUE}")
        print("=" * 80)
        print("🔍 BREVO CONNECTION DEBUG SUITE")
        print("Debugging: User reports Brevo API key configured but showing 'not connected'")
        print("=" * 80)
        print(f"{Colors.ENDC}")
        
        print_info(f"Testing against: {API_BASE}")
        
        debug_steps = [
            ("Current Brevo Status Check", self.debug_current_brevo_status),
            ("Environment Variables Check", self.debug_environment_variables),
            ("Service Initialization Test", self.debug_service_initialization),
            ("API Key Validation", self.debug_api_key_validation),
            ("Manual Connection Test", self.debug_manual_connection_test),
            ("Error Analysis & Solutions", self.debug_error_logging),
        ]
        
        results = []
        for step_name, step_func in debug_steps:
            try:
                print_info(f"\n🔄 Running: {step_name}")
                result = step_func()
                results.append((step_name, result))
                
                if result:
                    print_success(f"✅ {step_name} - PASSED")
                else:
                    print_error(f"❌ {step_name} - FAILED")
                    
            except Exception as e:
                print_error(f"💥 {step_name} - CRASHED: {str(e)}")
                results.append((step_name, False))
        
        # Summary
        print(f"\n{Colors.BOLD}{Colors.BLUE}{'='*80}{Colors.ENDC}")
        print(f"{Colors.BOLD}{Colors.BLUE}🔍 DEBUG SUMMARY{Colors.ENDC}")
        print(f"{Colors.BOLD}{Colors.BLUE}{'='*80}{Colors.ENDC}")
        
        passed = sum(1 for _, result in results if result)
        total = len(results)
        
        for step_name, result in results:
            if result:
                print_success(f"✅ {step_name}")
            else:
                print_error(f"❌ {step_name}")
        
        print(f"\n{Colors.BOLD}RESULTS: {passed}/{total} debug steps completed successfully{Colors.ENDC}")
        
        if passed == total:
            print_success("🎉 All debug steps passed - Brevo should be working!")
        else:
            print_warning(f"⚠️ {total - passed} issues found - check the failed steps above")
        
        return passed == total

def main():
    debugger = BrevoConnectionDebugger()
    return debugger.run_comprehensive_debug()

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)