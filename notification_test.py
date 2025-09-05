#!/usr/bin/env python3
"""
Notification System Testing Suite for TaskFlow Pro
Focus: Testing WhatsApp & Email Notification Delivery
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

class NotificationTester:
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

    def test_emergent_llm_key_validity(self):
        """Test if the Emergent LLM key is a valid OpenAI API key"""
        print_test_header("Emergent LLM Key Validity Test")
        
        if not EMERGENT_LLM_KEY:
            print_error("No Emergent LLM key found in environment")
            return False
            
        print_info(f"Testing key: {EMERGENT_LLM_KEY}")
        
        try:
            # Test the key with a simple OpenAI API call
            headers = {
                "Authorization": f"Bearer {EMERGENT_LLM_KEY}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "model": "gpt-3.5-turbo",
                "messages": [
                    {"role": "user", "content": "Hello, this is a test message."}
                ],
                "max_tokens": 5
            }
            
            response = requests.post(
                "https://api.openai.com/v1/chat/completions",
                headers=headers,
                json=payload,
                timeout=30
            )
            
            print_info(f"OpenAI API Response Status: {response.status_code}")
            
            if response.status_code == 200:
                print_success("Emergent LLM key is VALID - OpenAI API accepts it")
                return True
            elif response.status_code == 401:
                print_error("Emergent LLM key is INVALID - 401 Unauthorized from OpenAI")
                print_error("This is the ROOT CAUSE of notification delivery failure")
                return False
            else:
                print_warning(f"Unexpected response from OpenAI API: {response.status_code}")
                print_info(f"Response: {response.text}")
                return False
                
        except Exception as e:
            print_error(f"Error testing Emergent LLM key: {str(e)}")
            return False

    def get_demo_users_and_tasks(self):
        """Get demo users and tasks for testing"""
        print_test_header("Getting Demo Data for Testing")
        
        # Login as admin to get all users and tasks
        admin_token, _ = self.login_user("admin", "admin123")
        if not admin_token:
            return None, None, None
            
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        try:
            # Get all users
            users_response = self.session.get(f"{API_BASE}/users", headers=headers)
            if users_response.status_code != 200:
                print_error(f"Failed to get users: {users_response.status_code}")
                return None, None, None
                
            users = users_response.json()
            print_info(f"Found {len(users)} users")
            
            # Find Sudhakar (team member)
            sudhakar = None
            manager_user = None
            
            for user in users:
                if "sudhakar" in user['full_name'].lower():
                    sudhakar = user
                    print_success(f"Found Sudhakar: {user['full_name']} ({user['username']})")
                elif user['role'] == 'project_manager':
                    manager_user = user
                    print_info(f"Found manager: {user['full_name']} ({user['username']})")
            
            if not sudhakar:
                print_warning("Sudhakar not found, will use first team member")
                for user in users:
                    if user['role'] == 'team_member':
                        sudhakar = user
                        break
            
            # Get tasks assigned to Sudhakar
            tasks_response = self.session.get(f"{API_BASE}/tasks", headers=headers)
            if tasks_response.status_code != 200:
                print_error(f"Failed to get tasks: {tasks_response.status_code}")
                return None, None, None
                
            tasks = tasks_response.json()
            sudhakar_tasks = [task for task in tasks if task['assigned_to'] == sudhakar['id']] if sudhakar else []
            
            print_info(f"Found {len(sudhakar_tasks)} tasks assigned to {sudhakar['full_name'] if sudhakar else 'team member'}")
            
            return sudhakar, manager_user, sudhakar_tasks
            
        except Exception as e:
            print_error(f"Error getting demo data: {str(e)}")
            return None, None, None

    def test_notification_api_endpoint(self):
        """Test the POST /api/tasks/{task_id}/reminders endpoint"""
        print_test_header("Notification API Endpoint Test")
        
        # Get demo data
        sudhakar, manager_user, tasks = self.get_demo_users_and_tasks()
        if not sudhakar or not manager_user or not tasks:
            print_error("Cannot proceed without demo data")
            return False
            
        # Login as manager
        manager_token, _ = self.login_user("manager", "manager123")
        if not manager_token:
            return False
            
        headers = {"Authorization": f"Bearer {manager_token}"}
        
        try:
            # Use first task assigned to Sudhakar
            task = tasks[0]
            task_id = task['id']
            
            print_info(f"Testing with task: {task['title']}")
            print_info(f"Assigned to: {sudhakar['full_name']} ({sudhakar['email']})")
            print_info(f"Phone: {sudhakar.get('phone_number', 'Not set')}")
            
            # Test email notification
            reminder_data = {
                "message": "URGENT: Please complete this task as soon as possible. This is a test reminder from the notification system.",
                "send_email": True,
                "send_whatsapp": False
            }
            
            response = self.session.post(
                f"{API_BASE}/tasks/{task_id}/reminders",
                json=reminder_data,
                headers=headers
            )
            
            print_info(f"API Response Status: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                print_success("Reminder API endpoint working - returns 200 OK")
                print_info(f"Reminder ID: {result['id']}")
                print_info(f"Email sent status: {result['email_sent']}")
                print_info(f"WhatsApp sent status: {result['whatsapp_sent']}")
                
                # Check if email was actually sent
                if result['email_sent']:
                    print_success("Email notification marked as SENT")
                else:
                    print_error("Email notification marked as FAILED")
                    
                return result['email_sent']  # Return actual delivery status
            else:
                print_error(f"Reminder API failed: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            print_error(f"Notification API test error: {str(e)}")
            return False

    def test_whatsapp_notification_api(self):
        """Test WhatsApp notification specifically"""
        print_test_header("WhatsApp Notification API Test")
        
        # Get demo data
        sudhakar, manager_user, tasks = self.get_demo_users_and_tasks()
        if not sudhakar or not manager_user or not tasks:
            print_error("Cannot proceed without demo data")
            return False
            
        # Check if Sudhakar has a phone number
        if not sudhakar.get('phone_number'):
            print_warning("Sudhakar has no phone number set - testing graceful handling")
        else:
            print_info(f"Sudhakar's phone: {sudhakar['phone_number']}")
            
        # Login as manager
        manager_token, _ = self.login_user("manager", "manager123")
        if not manager_token:
            return False
            
        headers = {"Authorization": f"Bearer {manager_token}"}
        
        try:
            # Use first task assigned to Sudhakar
            task = tasks[0]
            task_id = task['id']
            
            # Test WhatsApp notification
            reminder_data = {
                "message": "🔔 URGENT TASK REMINDER: Please check your assigned task and update the status. This is a WhatsApp test notification.",
                "send_email": False,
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
                print_success("WhatsApp reminder API endpoint working - returns 200 OK")
                print_info(f"Reminder ID: {result['id']}")
                print_info(f"WhatsApp sent status: {result['whatsapp_sent']}")
                
                # Check if WhatsApp was actually sent
                if result['whatsapp_sent']:
                    print_success("WhatsApp notification marked as SENT")
                    return True
                else:
                    print_error("WhatsApp notification marked as FAILED")
                    if not sudhakar.get('phone_number'):
                        print_info("Expected failure - no phone number set")
                        return True  # This is expected behavior
                    else:
                        print_error("Unexpected failure - phone number is set but WhatsApp failed")
                        return False
            else:
                print_error(f"WhatsApp reminder API failed: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            print_error(f"WhatsApp notification test error: {str(e)}")
            return False

    def test_combined_notifications(self):
        """Test sending both email and WhatsApp notifications"""
        print_test_header("Combined Email + WhatsApp Notification Test")
        
        # Get demo data
        sudhakar, manager_user, tasks = self.get_demo_users_and_tasks()
        if not sudhakar or not manager_user or not tasks:
            print_error("Cannot proceed without demo data")
            return False
            
        # Login as manager
        manager_token, _ = self.login_user("manager", "manager123")
        if not manager_token:
            return False
            
        headers = {"Authorization": f"Bearer {manager_token}"}
        
        try:
            # Use first task assigned to Sudhakar
            task = tasks[0]
            task_id = task['id']
            
            print_info(f"Testing combined notifications for task: {task['title']}")
            
            # Test both email and WhatsApp
            reminder_data = {
                "message": "CRITICAL: This task requires immediate attention. Please complete and update status ASAP. Testing both email and WhatsApp delivery.",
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
                print_success("Combined notification API working - returns 200 OK")
                print_info(f"Reminder ID: {result['id']}")
                print_info(f"Email sent status: {result['email_sent']}")
                print_info(f"WhatsApp sent status: {result['whatsapp_sent']}")
                
                # Analyze results
                email_success = result['email_sent']
                whatsapp_success = result['whatsapp_sent']
                
                if email_success and whatsapp_success:
                    print_success("Both email and WhatsApp notifications sent successfully")
                    return True
                elif email_success:
                    print_warning("Email sent but WhatsApp failed")
                    return False
                elif whatsapp_success:
                    print_warning("WhatsApp sent but email failed")
                    return False
                else:
                    print_error("Both email and WhatsApp notifications failed")
                    return False
            else:
                print_error(f"Combined notification API failed: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            print_error(f"Combined notification test error: {str(e)}")
            return False

    def test_team_member_permission_block(self):
        """Test that team members cannot send reminders"""
        print_test_header("Team Member Permission Block Test")
        
        # Get demo data
        sudhakar, manager_user, tasks = self.get_demo_users_and_tasks()
        if not sudhakar or not tasks:
            print_error("Cannot proceed without demo data")
            return False
            
        # Login as team member (Sudhakar)
        member_token, _ = self.login_user("member", "member123")
        if not member_token:
            return False
            
        headers = {"Authorization": f"Bearer {member_token}"}
        
        try:
            # Try to send reminder as team member
            task = tasks[0]
            task_id = task['id']
            
            reminder_data = {
                "message": "This should fail - team members cannot send reminders",
                "send_email": True,
                "send_whatsapp": False
            }
            
            response = self.session.post(
                f"{API_BASE}/tasks/{task_id}/reminders",
                json=reminder_data,
                headers=headers
            )
            
            print_info(f"API Response Status: {response.status_code}")
            
            if response.status_code == 403:
                print_success("Correctly blocks team members from sending reminders (403 Forbidden)")
                return True
            else:
                print_error(f"Should block team members, got {response.status_code}")
                return False
                
        except Exception as e:
            print_error(f"Permission block test error: {str(e)}")
            return False

def main():
    print(f"{Colors.BOLD}{Colors.BLUE}")
    print("=" * 80)
    print("TaskFlow Pro - Notification System Test Suite")
    print("=" * 80)
    print(f"{Colors.ENDC}")
    
    print_info(f"Testing against: {API_BASE}")
    print_info(f"Emergent LLM Key: {EMERGENT_LLM_KEY[:20]}..." if EMERGENT_LLM_KEY else "No key found")
    
    tester = NotificationTester()
    
    # Run notification-focused tests
    tests = [
        ("Emergent LLM Key Validity", tester.test_emergent_llm_key_validity),
        ("Notification API Endpoint", tester.test_notification_api_endpoint),
        ("WhatsApp Notification API", tester.test_whatsapp_notification_api),
        ("Combined Notifications", tester.test_combined_notifications),
        ("Team Member Permission Block", tester.test_team_member_permission_block),
    ]
    
    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print_error(f"Test {test_name} crashed: {str(e)}")
            results.append((test_name, False))
    
    # Print summary
    print(f"\n{Colors.BOLD}{Colors.BLUE}{'='*80}{Colors.ENDC}")
    print(f"{Colors.BOLD}{Colors.BLUE}NOTIFICATION TEST SUMMARY{Colors.ENDC}")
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
    
    # Specific analysis for notification issues
    print(f"\n{Colors.BOLD}{Colors.YELLOW}NOTIFICATION DELIVERY ANALYSIS:{Colors.ENDC}")
    
    key_valid = results[0][1] if len(results) > 0 else False
    api_working = results[1][1] if len(results) > 1 else False
    
    if not key_valid:
        print_error("🔑 ROOT CAUSE IDENTIFIED: Emergent LLM key is not a valid OpenAI API key")
        print_error("   This causes 401 errors preventing actual notification delivery")
        print_error("   API returns success but notifications are never sent")
    
    if api_working and not key_valid:
        print_warning("📧 API endpoints work correctly but notifications fail due to invalid key")
        print_info("   Solution: Replace EMERGENT_LLM_KEY with valid OpenAI API key")
    
    if passed == total:
        print_success("🎉 All notification tests PASSED!")
        return True
    else:
        print_error(f"❌ {total - passed} tests FAILED")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)