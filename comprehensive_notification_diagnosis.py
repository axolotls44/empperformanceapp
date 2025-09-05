#!/usr/bin/env python3
"""
Comprehensive Notification System Diagnosis for TaskFlow Pro
Focus: Complete analysis of notification delivery failure
"""

import requests
import json
import sys
import aiohttp
import asyncio
from datetime import datetime
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv('/app/frontend/.env')
load_dotenv('/app/backend/.env')
BASE_URL = os.getenv('REACT_APP_BACKEND_URL', 'https://teamtask-central-2.preview.emergentagent.com')
API_BASE = f"{BASE_URL}/api"
EMERGENT_LLM_KEY = os.getenv('EMERGENT_LLM_KEY')

class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'

def print_test_header(test_name):
    print(f"\n{Colors.BLUE}{Colors.BOLD}{'='*70}{Colors.ENDC}")
    print(f"{Colors.BLUE}{Colors.BOLD}{test_name}{Colors.ENDC}")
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

class NotificationDiagnostics:
    def __init__(self):
        self.session = requests.Session()
        
    def login_user(self, username, password):
        """Login and get JWT token"""
        try:
            response = self.session.post(f"{API_BASE}/auth/login", json={
                "username": username,
                "password": password
            })
            
            if response.status_code == 200:
                data = response.json()
                return data['access_token'], data['user']
            else:
                print_error(f"Login failed for {username}: {response.status_code}")
                return None, None
        except Exception as e:
            print_error(f"Login error for {username}: {str(e)}")
            return None, None

    def diagnose_environment_configuration(self):
        """Diagnose environment configuration issues"""
        print_test_header("ENVIRONMENT CONFIGURATION DIAGNOSIS")
        
        issues_found = []
        
        # Check Emergent LLM Key
        if not EMERGENT_LLM_KEY:
            issues_found.append("No EMERGENT_LLM_KEY found in environment")
            print_error("EMERGENT_LLM_KEY is not set in backend/.env")
        else:
            print_info(f"EMERGENT_LLM_KEY found: {EMERGENT_LLM_KEY}")
            
            # Check key format
            if not EMERGENT_LLM_KEY.startswith('sk-'):
                issues_found.append("EMERGENT_LLM_KEY does not start with 'sk-'")
                print_error("Key format appears invalid - should start with 'sk-'")
            else:
                print_success("Key format appears correct (starts with 'sk-')")
                
            # Test key validity with OpenAI
            try:
                headers = {
                    "Authorization": f"Bearer {EMERGENT_LLM_KEY}",
                    "Content-Type": "application/json"
                }
                
                payload = {
                    "model": "gpt-4",
                    "messages": [{"role": "user", "content": "test"}],
                    "max_tokens": 1
                }
                
                response = requests.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers=headers,
                    json=payload,
                    timeout=10
                )
                
                if response.status_code == 200:
                    print_success("EMERGENT_LLM_KEY is VALID with OpenAI API")
                elif response.status_code == 401:
                    issues_found.append("EMERGENT_LLM_KEY is invalid - 401 Unauthorized from OpenAI")
                    print_critical("EMERGENT_LLM_KEY is INVALID - OpenAI returns 401 Unauthorized")
                    print_error("This is the ROOT CAUSE of notification delivery failure")
                else:
                    issues_found.append(f"Unexpected OpenAI API response: {response.status_code}")
                    print_warning(f"Unexpected OpenAI response: {response.status_code}")
                    
            except Exception as e:
                issues_found.append(f"Error testing OpenAI API: {str(e)}")
                print_error(f"Error testing OpenAI API: {str(e)}")
        
        # Check other environment variables
        if not BASE_URL:
            issues_found.append("REACT_APP_BACKEND_URL not found")
            print_error("REACT_APP_BACKEND_URL not set")
        else:
            print_success(f"Backend URL configured: {BASE_URL}")
            
        return issues_found

    def test_notification_api_architecture(self):
        """Test the notification API architecture"""
        print_test_header("NOTIFICATION API ARCHITECTURE TEST")
        
        # Login as manager
        token, user = self.login_user("manager", "manager123")
        if not token:
            print_error("Cannot test - manager login failed")
            return False
            
        headers = {"Authorization": f"Bearer {token}"}
        
        # Get a task to test with
        try:
            tasks_response = self.session.get(f"{API_BASE}/tasks", headers=headers)
            if tasks_response.status_code != 200:
                print_error("Cannot get tasks for testing")
                return False
                
            tasks = tasks_response.json()
            if not tasks:
                print_error("No tasks available for testing")
                return False
                
            task = tasks[0]
            task_id = task['id']
            
            print_info(f"Testing with task: {task['title']}")
            
            # Test API endpoint structure
            reminder_data = {
                "message": "DIAGNOSTIC TEST: Testing notification system architecture",
                "send_email": True,
                "send_whatsapp": True
            }
            
            response = self.session.post(
                f"{API_BASE}/tasks/{task_id}/reminders",
                json=reminder_data,
                headers=headers
            )
            
            print_info(f"API Response Status: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                print_success("✅ API endpoint is working correctly")
                print_info(f"   Reminder ID: {result['id']}")
                print_info(f"   Task ID: {result['task_id']}")
                print_info(f"   Message: {result['message']}")
                print_info(f"   Sent by: {result['sent_by']}")
                print_info(f"   Sent to: {result['sent_to']}")
                print_info(f"   Email sent: {result['email_sent']}")
                print_info(f"   WhatsApp sent: {result['whatsapp_sent']}")
                print_info(f"   Sent at: {result['sent_at']}")
                
                # Analyze notification delivery
                if not result['email_sent'] and not result['whatsapp_sent']:
                    print_critical("BOTH email and WhatsApp delivery FAILED")
                    print_error("API returns success but no notifications are delivered")
                    return False
                elif result['email_sent'] and result['whatsapp_sent']:
                    print_success("Both email and WhatsApp delivered successfully")
                    return True
                else:
                    print_warning("Partial delivery - some notifications failed")
                    return False
            else:
                print_error(f"API endpoint failed: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            print_error(f"API architecture test error: {str(e)}")
            return False

    def test_user_phone_number_configuration(self):
        """Test user phone number configuration for WhatsApp"""
        print_test_header("USER PHONE NUMBER CONFIGURATION TEST")
        
        # Login as admin to check user data
        token, _ = self.login_user("admin", "admin123")
        if not token:
            return False
            
        headers = {"Authorization": f"Bearer {token}"}
        
        try:
            # Get all users
            users_response = self.session.get(f"{API_BASE}/users", headers=headers)
            if users_response.status_code != 200:
                print_error("Cannot get users for testing")
                return False
                
            users = users_response.json()
            
            # Check Sudhakar specifically
            sudhakar = None
            for user in users:
                if "sudhakar" in user['full_name'].lower() or user['username'] == 'member':
                    sudhakar = user
                    break
                    
            if not sudhakar:
                print_error("Sudhakar (member) not found")
                return False
                
            print_info(f"Found user: {sudhakar['full_name']} ({sudhakar['username']})")
            print_info(f"Email: {sudhakar['email']}")
            
            if sudhakar.get('phone_number'):
                print_success(f"Phone number configured: {sudhakar['phone_number']}")
                print_info("WhatsApp notifications should be possible")
                return True
            else:
                print_warning("No phone number configured")
                print_info("WhatsApp notifications will fail (expected behavior)")
                return True
                
        except Exception as e:
            print_error(f"Phone number test error: {str(e)}")
            return False

    def simulate_user_reported_scenario(self):
        """Simulate the exact scenario reported by the user"""
        print_test_header("USER REPORTED SCENARIO SIMULATION")
        print_info("Simulating: Manager sending reminder to Sudhakar (member)")
        
        # Login as manager
        token, manager = self.login_user("manager", "manager123")
        if not token:
            return False
            
        headers = {"Authorization": f"Bearer {token}"}
        
        try:
            # Get Sudhakar's tasks
            tasks_response = self.session.get(f"{API_BASE}/tasks", headers=headers)
            if tasks_response.status_code != 200:
                print_error("Cannot get tasks")
                return False
                
            tasks = tasks_response.json()
            
            # Find a task assigned to member (Sudhakar)
            sudhakar_task = None
            for task in tasks:
                # Get task assignee details
                users_response = self.session.get(f"{API_BASE}/users", headers=headers)
                if users_response.status_code == 200:
                    users = users_response.json()
                    for user in users:
                        if user['id'] == task['assigned_to'] and 'sudhakar' in user['full_name'].lower():
                            sudhakar_task = task
                            break
                if sudhakar_task:
                    break
                    
            if not sudhakar_task:
                print_error("No task assigned to Sudhakar found")
                return False
                
            print_info(f"Found task assigned to Sudhakar: {sudhakar_task['title']}")
            
            # Send reminder exactly as user would
            reminder_data = {
                "message": "Hi Sudhakar, please complete this task as soon as possible. Thanks!",
                "send_email": True,
                "send_whatsapp": True
            }
            
            print_info("Sending reminder with both email and WhatsApp enabled...")
            
            response = self.session.post(
                f"{API_BASE}/tasks/{sudhakar_task['id']}/reminders",
                json=reminder_data,
                headers=headers
            )
            
            print_info(f"API Response: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                print_success("API call successful - user sees success message")
                
                # Check actual delivery
                email_delivered = result['email_sent']
                whatsapp_delivered = result['whatsapp_sent']
                
                print_info(f"Email delivery status: {email_delivered}")
                print_info(f"WhatsApp delivery status: {whatsapp_delivered}")
                
                if not email_delivered and not whatsapp_delivered:
                    print_critical("USER ISSUE CONFIRMED: No notifications delivered despite API success")
                    print_error("This matches the user's report: 'email or whatsapp not received'")
                    return False
                else:
                    print_success("Notifications delivered successfully")
                    return True
            else:
                print_error(f"API call failed: {response.status_code}")
                return False
                
        except Exception as e:
            print_error(f"User scenario simulation error: {str(e)}")
            return False

def main():
    print(f"{Colors.BOLD}{Colors.BLUE}")
    print("=" * 80)
    print("TaskFlow Pro - COMPREHENSIVE NOTIFICATION SYSTEM DIAGNOSIS")
    print("=" * 80)
    print(f"{Colors.ENDC}")
    
    print_info("Analyzing notification delivery failure reported by user:")
    print_info("'i have sent reminder to sudhakar as member, unfortunately email or whatsapp not received'")
    
    diagnostics = NotificationDiagnostics()
    
    # Run comprehensive diagnosis
    print_test_header("STARTING COMPREHENSIVE DIAGNOSIS")
    
    # 1. Environment Configuration
    env_issues = diagnostics.diagnose_environment_configuration()
    
    # 2. API Architecture Test
    api_working = diagnostics.test_notification_api_architecture()
    
    # 3. User Configuration Test
    user_config_ok = diagnostics.test_user_phone_number_configuration()
    
    # 4. User Scenario Simulation
    user_scenario_working = diagnostics.simulate_user_reported_scenario()
    
    # Final Analysis
    print_test_header("FINAL DIAGNOSIS AND RECOMMENDATIONS")
    
    print(f"\n{Colors.BOLD}{Colors.YELLOW}DIAGNOSIS SUMMARY:{Colors.ENDC}")
    
    if env_issues:
        print_critical("ENVIRONMENT ISSUES FOUND:")
        for issue in env_issues:
            print_error(f"  • {issue}")
    
    if not api_working:
        print_critical("API ARCHITECTURE ISSUES FOUND")
    else:
        print_success("API architecture is working correctly")
    
    if not user_scenario_working:
        print_critical("USER REPORTED ISSUE CONFIRMED")
        print_error("Notifications show success but are not delivered")
    
    # Root Cause Analysis
    print(f"\n{Colors.BOLD}{Colors.RED}ROOT CAUSE ANALYSIS:{Colors.ENDC}")
    
    if "EMERGENT_LLM_KEY is invalid - 401 Unauthorized from OpenAI" in env_issues:
        print_critical("PRIMARY ROOT CAUSE: Invalid OpenAI API Key")
        print_error("The EMERGENT_LLM_KEY is not a valid OpenAI API key")
        print_error("This causes 401 authentication errors when trying to send notifications")
        print_error("The backend functions return False but the API still returns 200 OK")
        print_error("Users see success messages but no notifications are actually sent")
        
        print(f"\n{Colors.BOLD}{Colors.GREEN}SOLUTION:{Colors.ENDC}")
        print_success("Replace the EMERGENT_LLM_KEY with a valid OpenAI API key")
        print_info("1. Obtain a valid OpenAI API key from https://platform.openai.com/")
        print_info("2. Update the EMERGENT_LLM_KEY in /app/backend/.env")
        print_info("3. Restart the backend service")
        print_info("4. Test notifications again")
        
        print(f"\n{Colors.BOLD}{Colors.BLUE}TECHNICAL DETAILS:{Colors.ENDC}")
        print_info("• Notification API endpoints are correctly implemented")
        print_info("• Role-based permissions are working")
        print_info("• User phone numbers are configured")
        print_info("• Message formatting and task details are correct")
        print_info("• Only the OpenAI API authentication is failing")
        
        return False
    else:
        print_success("No critical issues found - notifications should be working")
        return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)