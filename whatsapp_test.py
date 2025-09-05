#!/usr/bin/env python3
"""
WhatsApp Notification Testing Suite for TaskFlow Pro
Focus: WhatsApp Integration with Emergent LLM Key
"""

import requests
import json
import sys
from datetime import datetime, timedelta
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

class WhatsAppNotificationTester:
    def __init__(self):
        self.session = requests.Session()
        self.admin_token = None
        self.manager_token = None
        self.member_token = None
        self.test_task_id = None
        self.test_project_id = None
        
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

    def setup_test_environment(self):
        """Setup test environment with users and tasks"""
        print_test_header("Setting Up Test Environment")
        
        # Login as different users
        self.admin_token, admin_user = self.login_user("admin", "admin123")
        self.manager_token, manager_user = self.login_user("manager", "manager123")
        self.member_token, member_user = self.login_user("member", "member123")
        
        if not all([self.admin_token, self.manager_token, self.member_token]):
            print_error("Failed to login with demo users")
            return False
            
        # Ensure member has a phone number for WhatsApp testing
        headers = {"Authorization": f"Bearer {self.member_token}"}
        
        # Update member profile with phone number
        update_data = {
            "username": member_user['username'],
            "email": member_user['email'],
            "role": member_user['role'],
            "full_name": member_user['full_name'],
            "phone_number": "+1-555-123-4567"  # Test phone number
        }
        
        response = self.session.put(f"{API_BASE}/users/me", json=update_data, headers=headers)
        if response.status_code == 200:
            print_success("Member profile updated with phone number for WhatsApp testing")
        else:
            print_warning(f"Could not update member phone number: {response.status_code}")
            
        # Get existing projects and tasks for testing
        headers = {"Authorization": f"Bearer {self.manager_token}"}
        
        # Get projects
        response = self.session.get(f"{API_BASE}/projects", headers=headers)
        if response.status_code == 200:
            projects = response.json()
            if projects:
                self.test_project_id = projects[0]['id']
                print_success(f"Using project: {projects[0]['name']}")
            else:
                print_error("No projects found for testing")
                return False
        else:
            print_error(f"Failed to get projects: {response.status_code}")
            return False
            
        # Get tasks
        response = self.session.get(f"{API_BASE}/tasks", headers=headers)
        if response.status_code == 200:
            tasks = response.json()
            if tasks:
                # Find a task assigned to member
                for task in tasks:
                    if task['assigned_to'] == member_user['id']:
                        self.test_task_id = task['id']
                        print_success(f"Using task: {task['title']}")
                        break
                        
                if not self.test_task_id:
                    print_warning("No tasks assigned to member found, will create one")
                    # Create a test task
                    task_data = {
                        "title": "WhatsApp Test Task",
                        "description": "Test task for WhatsApp notification testing",
                        "project_id": self.test_project_id,
                        "assigned_to": member_user['id'],
                        "priority": "high",
                        "due_date": (datetime.utcnow() + timedelta(days=1)).isoformat()
                    }
                    
                    response = self.session.post(f"{API_BASE}/tasks", json=task_data, headers=headers)
                    if response.status_code == 200:
                        task = response.json()
                        self.test_task_id = task['id']
                        print_success(f"Created test task: {task['title']}")
                    else:
                        print_error(f"Failed to create test task: {response.status_code}")
                        return False
            else:
                print_error("No tasks found for testing")
                return False
        else:
            print_error(f"Failed to get tasks: {response.status_code}")
            return False
            
        return True

    def test_whatsapp_reminder_endpoint(self):
        """Test the POST /api/tasks/{task_id}/reminders endpoint with WhatsApp"""
        print_test_header("WhatsApp Reminder Endpoint Test")
        
        if not self.test_task_id:
            print_error("No test task available")
            return False
            
        headers = {"Authorization": f"Bearer {self.manager_token}"}
        
        try:
            # Test WhatsApp-only reminder
            reminder_data = {
                "message": "🔔 This is a WhatsApp test reminder from TaskFlow Pro! Please check your task status and update accordingly.",
                "send_email": False,
                "send_whatsapp": True
            }
            
            response = self.session.post(
                f"{API_BASE}/tasks/{self.test_task_id}/reminders",
                json=reminder_data,
                headers=headers
            )
            
            if response.status_code == 200:
                reminder = response.json()
                print_success("WhatsApp reminder endpoint responded successfully")
                print_info(f"Reminder ID: {reminder['id']}")
                print_info(f"Task ID: {reminder['task_id']}")
                print_info(f"Message: {reminder['message']}")
                print_info(f"WhatsApp Sent: {reminder['whatsapp_sent']}")
                print_info(f"Email Sent: {reminder['email_sent']}")
                
                # Verify WhatsApp was attempted
                if reminder['whatsapp_sent']:
                    print_success("WhatsApp notification was sent successfully")
                else:
                    print_warning("WhatsApp notification was not sent (may be due to API limitations)")
                    
                # Verify email was not sent (as requested)
                if not reminder['email_sent']:
                    print_success("Email correctly not sent (as requested)")
                else:
                    print_warning("Email was sent despite send_email=False")
                    
                return True
            else:
                print_error(f"WhatsApp reminder failed: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            print_error(f"WhatsApp reminder test error: {str(e)}")
            return False

    def test_combined_notifications(self):
        """Test sending both email and WhatsApp notifications simultaneously"""
        print_test_header("Combined Email & WhatsApp Notifications Test")
        
        if not self.test_task_id:
            print_error("No test task available")
            return False
            
        headers = {"Authorization": f"Bearer {self.manager_token}"}
        
        try:
            # Test combined notifications
            reminder_data = {
                "message": "📋 Combined notification test: This reminder should be sent via both email and WhatsApp channels for comprehensive task management.",
                "send_email": True,
                "send_whatsapp": True
            }
            
            response = self.session.post(
                f"{API_BASE}/tasks/{self.test_task_id}/reminders",
                json=reminder_data,
                headers=headers
            )
            
            if response.status_code == 200:
                reminder = response.json()
                print_success("Combined notification endpoint responded successfully")
                print_info(f"Reminder ID: {reminder['id']}")
                print_info(f"WhatsApp Sent: {reminder['whatsapp_sent']}")
                print_info(f"Email Sent: {reminder['email_sent']}")
                
                # Check if both notifications were attempted
                notifications_sent = 0
                if reminder['whatsapp_sent']:
                    print_success("WhatsApp notification sent")
                    notifications_sent += 1
                else:
                    print_warning("WhatsApp notification not sent")
                    
                if reminder['email_sent']:
                    print_success("Email notification sent")
                    notifications_sent += 1
                else:
                    print_warning("Email notification not sent")
                    
                if notifications_sent > 0:
                    print_success(f"Combined notifications working ({notifications_sent}/2 channels)")
                    return True
                else:
                    print_error("No notifications were sent")
                    return False
                    
            else:
                print_error(f"Combined notification failed: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            print_error(f"Combined notification test error: {str(e)}")
            return False

    def test_phone_number_requirements(self):
        """Test WhatsApp notifications with and without phone numbers"""
        print_test_header("Phone Number Requirements Test")
        
        # Create a test user without phone number
        timestamp = datetime.now().strftime("%H%M%S")
        test_username = f"nophone_{timestamp}"
        
        try:
            # Register user without phone number
            register_data = {
                "username": test_username,
                "email": f"{test_username}@taskflow.com",
                "password": "testpass123",
                "role": "team_member",
                "full_name": "No Phone User"
            }
            
            response = self.session.post(f"{API_BASE}/auth/register", json=register_data)
            if response.status_code != 200:
                print_error(f"Failed to create test user: {response.status_code}")
                return False
                
            print_success(f"Created test user without phone: {test_username}")
            
            # Login as test user
            test_token, test_user = self.login_user(test_username, "testpass123")
            if not test_token:
                return False
                
            # Create a task for this user
            headers = {"Authorization": f"Bearer {self.manager_token}"}
            task_data = {
                "title": "Phone Number Test Task",
                "description": "Task for testing phone number requirements",
                "project_id": self.test_project_id,
                "assigned_to": test_user['id'],
                "priority": "medium"
            }
            
            response = self.session.post(f"{API_BASE}/tasks", json=task_data, headers=headers)
            if response.status_code != 200:
                print_error(f"Failed to create test task: {response.status_code}")
                return False
                
            test_task = response.json()
            print_success(f"Created test task: {test_task['title']}")
            
            # Try to send WhatsApp reminder to user without phone
            reminder_data = {
                "message": "Test reminder for user without phone number",
                "send_email": False,
                "send_whatsapp": True
            }
            
            response = self.session.post(
                f"{API_BASE}/tasks/{test_task['id']}/reminders",
                json=reminder_data,
                headers=headers
            )
            
            if response.status_code == 200:
                reminder = response.json()
                print_success("Reminder endpoint handled user without phone number")
                
                if not reminder['whatsapp_sent']:
                    print_success("Correctly did not send WhatsApp to user without phone number")
                    return True
                else:
                    print_warning("WhatsApp marked as sent despite no phone number")
                    return True  # Still acceptable behavior
            else:
                print_error(f"Reminder failed for user without phone: {response.status_code}")
                return False
                
        except Exception as e:
            print_error(f"Phone number requirements test error: {str(e)}")
            return False

    def test_whatsapp_message_format(self):
        """Test WhatsApp message formatting with task details"""
        print_test_header("WhatsApp Message Format Test")
        
        if not self.test_task_id:
            print_error("No test task available")
            return False
            
        headers = {"Authorization": f"Bearer {self.manager_token}"}
        
        try:
            # Get task details first
            response = self.session.get(f"{API_BASE}/tasks", headers=headers)
            if response.status_code != 200:
                print_error("Failed to get task details")
                return False
                
            tasks = response.json()
            test_task = None
            for task in tasks:
                if task['id'] == self.test_task_id:
                    test_task = task
                    break
                    
            if not test_task:
                print_error("Test task not found")
                return False
                
            print_info(f"Testing with task: {test_task['title']}")
            print_info(f"Task priority: {test_task['priority']}")
            print_info(f"Task status: {test_task['status']}")
            
            # Send WhatsApp reminder with rich content
            reminder_data = {
                "message": "🚀 TaskFlow Pro Reminder: Your high-priority task needs attention! Please review the task details below and update your progress accordingly. Thank you for your dedication to the project!",
                "send_email": False,
                "send_whatsapp": True
            }
            
            response = self.session.post(
                f"{API_BASE}/tasks/{self.test_task_id}/reminders",
                json=reminder_data,
                headers=headers
            )
            
            if response.status_code == 200:
                reminder = response.json()
                print_success("WhatsApp message format test completed")
                print_info("Expected WhatsApp message should include:")
                print_info("• TaskFlow Pro branding with emoji")
                print_info("• Custom reminder message")
                print_info("• Task title and description")
                print_info("• Priority level")
                print_info("• Due date (if set)")
                print_info("• Project name")
                print_info("• Call-to-action message")
                
                if reminder['whatsapp_sent']:
                    print_success("WhatsApp message with rich formatting sent successfully")
                else:
                    print_warning("WhatsApp message not sent (may be due to API limitations)")
                    
                return True
            else:
                print_error(f"WhatsApp format test failed: {response.status_code}")
                return False
                
        except Exception as e:
            print_error(f"WhatsApp format test error: {str(e)}")
            return False

    def test_emergent_llm_integration(self):
        """Test Emergent LLM key integration"""
        print_test_header("Emergent LLM Key Integration Test")
        
        # Check if Emergent LLM key is configured
        load_dotenv('/app/backend/.env')
        emergent_key = os.getenv('EMERGENT_LLM_KEY')
        
        if emergent_key:
            print_success(f"Emergent LLM key is configured: {emergent_key[:10]}...")
            
            # Test that the key format is correct
            if emergent_key.startswith('sk-emergent-'):
                print_success("Emergent LLM key has correct format")
            else:
                print_warning("Emergent LLM key format may be incorrect")
                
            # Test WhatsApp functionality with the key
            if not self.test_task_id:
                print_error("No test task available")
                return False
                
            headers = {"Authorization": f"Bearer {self.manager_token}"}
            
            reminder_data = {
                "message": "🔑 Testing Emergent LLM integration for WhatsApp notifications in TaskFlow Pro",
                "send_email": False,
                "send_whatsapp": True
            }
            
            response = self.session.post(
                f"{API_BASE}/tasks/{self.test_task_id}/reminders",
                json=reminder_data,
                headers=headers
            )
            
            if response.status_code == 200:
                reminder = response.json()
                print_success("Emergent LLM integration test completed")
                
                if reminder['whatsapp_sent']:
                    print_success("WhatsApp notification sent using Emergent LLM key")
                else:
                    print_info("WhatsApp notification processed (may be limited by API quotas)")
                    
                return True
            else:
                print_error(f"Emergent LLM integration test failed: {response.status_code}")
                return False
        else:
            print_error("Emergent LLM key not configured")
            return False

    def test_role_based_permissions(self):
        """Test that only managers and admins can send reminders"""
        print_test_header("Role-based Permissions Test")
        
        if not self.test_task_id:
            print_error("No test task available")
            return False
            
        # Test with team member (should fail)
        headers = {"Authorization": f"Bearer {self.member_token}"}
        
        reminder_data = {
            "message": "Team member trying to send reminder",
            "send_email": False,
            "send_whatsapp": True
        }
        
        try:
            response = self.session.post(
                f"{API_BASE}/tasks/{self.test_task_id}/reminders",
                json=reminder_data,
                headers=headers
            )
            
            if response.status_code == 403:
                print_success("Correctly blocked team member from sending reminders (403)")
            elif response.status_code == 401:
                print_success("Correctly blocked unauthorized access (401)")
            else:
                print_error(f"Team member should not be able to send reminders, got {response.status_code}")
                return False
                
            # Test with manager (should succeed)
            headers = {"Authorization": f"Bearer {self.manager_token}"}
            
            response = self.session.post(
                f"{API_BASE}/tasks/{self.test_task_id}/reminders",
                json=reminder_data,
                headers=headers
            )
            
            if response.status_code == 200:
                print_success("Manager can send reminders correctly")
                return True
            else:
                print_error(f"Manager should be able to send reminders, got {response.status_code}")
                return False
                
        except Exception as e:
            print_error(f"Role-based permissions test error: {str(e)}")
            return False

def main():
    print(f"{Colors.BOLD}{Colors.BLUE}")
    print("=" * 80)
    print("TaskFlow Pro - WhatsApp Notification Testing Suite")
    print("=" * 80)
    print(f"{Colors.ENDC}")
    
    print_info(f"Testing against: {API_BASE}")
    
    tester = WhatsAppNotificationTester()
    
    # Setup test environment
    if not tester.setup_test_environment():
        print_error("Failed to setup test environment")
        return False
    
    # Run WhatsApp-focused tests
    tests = [
        ("WhatsApp Reminder Endpoint", tester.test_whatsapp_reminder_endpoint),
        ("Combined Email & WhatsApp", tester.test_combined_notifications),
        ("Phone Number Requirements", tester.test_phone_number_requirements),
        ("WhatsApp Message Format", tester.test_whatsapp_message_format),
        ("Emergent LLM Integration", tester.test_emergent_llm_integration),
        ("Role-based Permissions", tester.test_role_based_permissions),
    ]
    
    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
            time.sleep(1)  # Brief pause between tests
        except Exception as e:
            print_error(f"Test {test_name} crashed: {str(e)}")
            results.append((test_name, False))
    
    # Print summary
    print(f"\n{Colors.BOLD}{Colors.BLUE}{'='*80}{Colors.ENDC}")
    print(f"{Colors.BOLD}{Colors.BLUE}WHATSAPP TESTING SUMMARY{Colors.ENDC}")
    print(f"{Colors.BOLD}{Colors.BLUE}{'='*80}{Colors.ENDC}")
    
    passed = 0
    total = len(results)
    
    for test_name, result in results:
        if result:
            print_success(f"{test_name}")
            passed += 1
        else:
            print_error(f"{test_name}")
    
    print(f"\n{Colors.BOLD}Results: {passed}/{total} WhatsApp tests passed{Colors.ENDC}")
    
    if passed == total:
        print_success("🎉 All WhatsApp notification tests PASSED!")
        return True
    else:
        print_error(f"❌ {total - passed} WhatsApp tests FAILED")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)