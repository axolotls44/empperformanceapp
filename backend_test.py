#!/usr/bin/env python3
"""
Backend API Testing Suite for TaskFlow Pro
Focus: Profile Update Functionality Testing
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

class ProfileUpdateTester:
    def __init__(self):
        self.session = requests.Session()
        self.tokens = {}
        self.users = {}
        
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
                self.tokens[username] = token
                self.users[username] = user
                print_success(f"Login successful for {username}")
                return token, user
            else:
                print_error(f"Login failed for {username}: {response.status_code} - {response.text}")
                return None, None
        except Exception as e:
            print_error(f"Login error for {username}: {str(e)}")
            return None, None

    def test_authentication_required(self):
        """Test that PUT /users/me requires authentication"""
        print_test_header("Authentication Required Test")
        
        try:
            # Test without token
            response = self.session.put(f"{API_BASE}/users/me", json={
                "username": "testuser",
                "email": "test@example.com",
                "password": "newpass123",
                "role": "team_member",
                "full_name": "Test User"
            })
            
            if response.status_code == 401:
                print_success("Correctly requires authentication (401 Unauthorized)")
                return True
            else:
                print_error(f"Expected 401, got {response.status_code}")
                return False
                
        except Exception as e:
            print_error(f"Authentication test error: {str(e)}")
            return False

    def test_valid_profile_update(self, username, password):
        """Test valid profile updates"""
        print_test_header(f"Valid Profile Update Test - {username}")
        
        # Login first
        token, original_user = self.login_user(username, password)
        if not token:
            return False
            
        headers = {"Authorization": f"Bearer {token}"}
        
        try:
            # Test updating profile with new data
            timestamp = datetime.now().strftime("%H%M%S")
            update_data = {
                "username": f"{original_user['username']}_updated_{timestamp}",
                "email": f"updated_{timestamp}@taskflow.com",
                "password": "newpassword123",
                "role": original_user['role'],  # Keep original role
                "full_name": f"{original_user['full_name']} Updated",
                "phone_number": f"+1234567{timestamp[-3:]}"
            }
            
            response = self.session.put(f"{API_BASE}/users/me", 
                                      json=update_data, 
                                      headers=headers)
            
            if response.status_code == 200:
                updated_user = response.json()
                
                # Verify updates
                success = True
                if updated_user['username'] != update_data['username']:
                    print_error(f"Username not updated: expected {update_data['username']}, got {updated_user['username']}")
                    success = False
                else:
                    print_success(f"Username updated: {updated_user['username']}")
                    
                if updated_user['email'] != update_data['email']:
                    print_error(f"Email not updated: expected {update_data['email']}, got {updated_user['email']}")
                    success = False
                else:
                    print_success(f"Email updated: {updated_user['email']}")
                    
                if updated_user['full_name'] != update_data['full_name']:
                    print_error(f"Full name not updated: expected {update_data['full_name']}, got {updated_user['full_name']}")
                    success = False
                else:
                    print_success(f"Full name updated: {updated_user['full_name']}")
                    
                if updated_user['phone_number'] != update_data['phone_number']:
                    print_error(f"Phone number not updated: expected {update_data['phone_number']}, got {updated_user['phone_number']}")
                    success = False
                else:
                    print_success(f"Phone number updated: {updated_user['phone_number']}")
                
                # Test login with new password
                new_token, _ = self.login_user(updated_user['username'], "newpassword123")
                if new_token:
                    print_success("Password successfully updated and hashed")
                else:
                    print_error("Password update failed - cannot login with new password")
                    success = False
                
                return success
            else:
                print_error(f"Profile update failed: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            print_error(f"Profile update test error: {str(e)}")
            return False

    def test_duplicate_validation(self):
        """Test duplicate username/email validation"""
        print_test_header("Duplicate Username/Email Validation Test")
        
        # Login two different users
        token1, user1 = self.login_user("admin", "admin123")
        token2, user2 = self.login_user("manager", "manager123")
        
        if not token1 or not token2:
            print_error("Could not login test users for duplicate validation")
            return False
            
        headers1 = {"Authorization": f"Bearer {token1}"}
        headers2 = {"Authorization": f"Bearer {token2}"}
        
        try:
            # Try to update manager's profile with admin's username
            update_data = {
                "username": user1['username'],  # Admin's username
                "email": "manager_new@taskflow.com",
                "password": "newpass123",
                "role": user2['role'],
                "full_name": user2['full_name']
            }
            
            response = self.session.put(f"{API_BASE}/users/me", 
                                      json=update_data, 
                                      headers=headers2)
            
            if response.status_code == 400:
                print_success("Correctly prevents duplicate username (400 Bad Request)")
                duplicate_username_test = True
            else:
                print_error(f"Should prevent duplicate username, got {response.status_code}")
                duplicate_username_test = False
            
            # Try to update manager's profile with admin's email
            update_data = {
                "username": "manager_new_username",
                "email": user1['email'],  # Admin's email
                "password": "newpass123",
                "role": user2['role'],
                "full_name": user2['full_name']
            }
            
            response = self.session.put(f"{API_BASE}/users/me", 
                                      json=update_data, 
                                      headers=headers2)
            
            if response.status_code == 400:
                print_success("Correctly prevents duplicate email (400 Bad Request)")
                duplicate_email_test = True
            else:
                print_error(f"Should prevent duplicate email, got {response.status_code}")
                duplicate_email_test = False
                
            return duplicate_username_test and duplicate_email_test
            
        except Exception as e:
            print_error(f"Duplicate validation test error: {str(e)}")
            return False

    def test_get_current_user_profile(self):
        """Test GET /users/me endpoint"""
        print_test_header("Get Current User Profile Test")
        
        token, original_user = self.login_user("member", "member123")
        if not token:
            return False
            
        headers = {"Authorization": f"Bearer {token}"}
        
        try:
            response = self.session.get(f"{API_BASE}/users/me", headers=headers)
            
            if response.status_code == 200:
                user_profile = response.json()
                
                # Verify profile data
                if user_profile['username'] == original_user['username']:
                    print_success(f"Profile retrieved successfully for {user_profile['username']}")
                    print_info(f"User ID: {user_profile['id']}")
                    print_info(f"Email: {user_profile['email']}")
                    print_info(f"Role: {user_profile['role']}")
                    print_info(f"Full Name: {user_profile['full_name']}")
                    return True
                else:
                    print_error("Profile data mismatch")
                    return False
            else:
                print_error(f"Get profile failed: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            print_error(f"Get profile test error: {str(e)}")
            return False

    def test_role_preservation(self):
        """Test that users cannot change their own role"""
        print_test_header("Role Preservation Test")
        
        token, original_user = self.login_user("member", "member123")
        if not token:
            return False
            
        headers = {"Authorization": f"Bearer {token}"}
        
        try:
            # Try to update role to admin
            update_data = {
                "username": original_user['username'],
                "email": original_user['email'],
                "password": "member123",
                "role": "admin",  # Try to escalate to admin
                "full_name": original_user['full_name']
            }
            
            response = self.session.put(f"{API_BASE}/users/me", 
                                      json=update_data, 
                                      headers=headers)
            
            if response.status_code == 200:
                updated_user = response.json()
                if updated_user['role'] == original_user['role']:
                    print_success("Role correctly preserved (cannot self-escalate)")
                    return True
                else:
                    print_error(f"Role escalation allowed: {original_user['role']} -> {updated_user['role']}")
                    return False
            else:
                print_error(f"Profile update failed: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            print_error(f"Role preservation test error: {str(e)}")
            return False

def main():
    print(f"{Colors.BOLD}{Colors.BLUE}")
    print("=" * 80)
    print("TaskFlow Pro - Profile Update Functionality Test Suite")
    print("=" * 80)
    print(f"{Colors.ENDC}")
    
    print_info(f"Testing against: {API_BASE}")
    
    tester = ProfileUpdateTester()
    
    # Run all tests
    tests = [
        ("Authentication Required", tester.test_authentication_required),
        ("Get Current User Profile", tester.test_get_current_user_profile),
        ("Valid Profile Update - Admin", lambda: tester.test_valid_profile_update("admin", "admin123")),
        ("Valid Profile Update - Manager", lambda: tester.test_valid_profile_update("manager", "manager123")),
        ("Valid Profile Update - Member", lambda: tester.test_valid_profile_update("member", "member123")),
        ("Duplicate Validation", tester.test_duplicate_validation),
        ("Role Preservation", tester.test_role_preservation),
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
        print_success("🎉 All profile update tests PASSED!")
        return True
    else:
        print_error(f"❌ {total - passed} tests FAILED")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)