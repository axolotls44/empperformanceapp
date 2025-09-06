#!/usr/bin/env python3
"""
Backend API Testing Suite for TaskFlow Pro
Focus: Comprehensive Projects Management with Role-based Access Control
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
            
            if response.status_code in [401, 403]:
                print_success(f"Correctly requires authentication ({response.status_code})")
                return True
            else:
                print_error(f"Expected 401 or 403, got {response.status_code}")
                return False
                
        except Exception as e:
            print_error(f"Authentication test error: {str(e)}")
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

    def test_profile_update_basic(self):
        """Test basic profile update functionality"""
        print_test_header("Basic Profile Update Test")
        
        # Login with a fresh member account
        token, original_user = self.login_user("member", "member123")
        if not token:
            return False
            
        headers = {"Authorization": f"Bearer {token}"}
        
        try:
            # Test updating profile with new data (keeping same username/email to avoid conflicts)
            timestamp = datetime.now().strftime("%H%M%S")
            update_data = {
                "username": original_user['username'],  # Keep same username
                "email": original_user['email'],        # Keep same email
                "password": "member123",                # Keep same password
                "role": original_user['role'],          # Keep original role
                "full_name": f"{original_user['full_name']} - Updated {timestamp}",
                "phone_number": f"+1555000{timestamp[-3:]}"
            }
            
            response = self.session.put(f"{API_BASE}/users/me", 
                                      json=update_data, 
                                      headers=headers)
            
            if response.status_code == 200:
                updated_user = response.json()
                
                # Verify updates
                success = True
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
                
                # Verify role is preserved
                if updated_user['role'] != original_user['role']:
                    print_error(f"Role changed unexpectedly: {original_user['role']} -> {updated_user['role']}")
                    success = False
                else:
                    print_success(f"Role correctly preserved: {updated_user['role']}")
                
                return success
            else:
                print_error(f"Profile update failed: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            print_error(f"Profile update test error: {str(e)}")
            return False

    def test_password_update(self):
        """Test password update functionality"""
        print_test_header("Password Update Test")
        
        # Create a test user first
        timestamp = datetime.now().strftime("%H%M%S")
        test_username = f"testuser_{timestamp}"
        test_password = "testpass123"
        new_password = "newpass456"
        
        # Register test user
        try:
            register_data = {
                "username": test_username,
                "email": f"{test_username}@taskflow.com",
                "password": test_password,
                "role": "team_member",
                "full_name": "Test User"
            }
            
            response = self.session.post(f"{API_BASE}/auth/register", json=register_data)
            if response.status_code != 200:
                print_error(f"Failed to create test user: {response.status_code}")
                return False
                
            print_success(f"Test user created: {test_username}")
            
            # Login with test user
            token, user = self.login_user(test_username, test_password)
            if not token:
                return False
                
            headers = {"Authorization": f"Bearer {token}"}
            
            # Update password
            update_data = {
                "username": user['username'],
                "email": user['email'],
                "password": new_password,
                "role": user['role'],
                "full_name": user['full_name']
            }
            
            response = self.session.put(f"{API_BASE}/users/me", 
                                      json=update_data, 
                                      headers=headers)
            
            if response.status_code == 200:
                print_success("Password update request successful")
                
                # Test login with new password
                new_token, _ = self.login_user(test_username, new_password)
                if new_token:
                    print_success("Password successfully updated and hashed")
                    return True
                else:
                    print_error("Password update failed - cannot login with new password")
                    return False
            else:
                print_error(f"Password update failed: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            print_error(f"Password update test error: {str(e)}")
            return False

    def test_duplicate_prevention(self):
        """Test duplicate username/email prevention"""
        print_test_header("Duplicate Prevention Test")
        
        # Get existing user data
        token, user = self.login_user("member", "member123")
        if not token:
            return False
            
        # Create a new test user
        timestamp = datetime.now().strftime("%H%M%S")
        test_username = f"testuser2_{timestamp}"
        
        try:
            # Register new test user
            register_data = {
                "username": test_username,
                "email": f"{test_username}@taskflow.com",
                "password": "testpass123",
                "role": "team_member",
                "full_name": "Test User 2"
            }
            
            response = self.session.post(f"{API_BASE}/auth/register", json=register_data)
            if response.status_code != 200:
                print_error(f"Failed to create test user: {response.status_code}")
                return False
                
            # Login with new test user
            test_token, test_user = self.login_user(test_username, "testpass123")
            if not test_token:
                return False
                
            headers = {"Authorization": f"Bearer {test_token}"}
            
            # Try to update with existing member's username
            update_data = {
                "username": user['username'],  # Existing username
                "email": test_user['email'],
                "password": "testpass123",
                "role": test_user['role'],
                "full_name": test_user['full_name']
            }
            
            response = self.session.put(f"{API_BASE}/users/me", 
                                      json=update_data, 
                                      headers=headers)
            
            if response.status_code == 400:
                print_success("Correctly prevents duplicate username (400 Bad Request)")
                return True
            else:
                print_error(f"Should prevent duplicate username, got {response.status_code}")
                return False
                
        except Exception as e:
            print_error(f"Duplicate prevention test error: {str(e)}")
            return False

def main():
    print(f"{Colors.BOLD}{Colors.BLUE}")
    print("=" * 80)
    print("TaskFlow Pro - Profile Update Functionality Test Suite")
    print("=" * 80)
    print(f"{Colors.ENDC}")
    
    print_info(f"Testing against: {API_BASE}")
    
    tester = ProfileUpdateTester()
    
    # Run focused tests for profile update functionality
    tests = [
        ("Authentication Required", tester.test_authentication_required),
        ("Get Current User Profile", tester.test_get_current_user_profile),
        ("Basic Profile Update", tester.test_profile_update_basic),
        ("Password Update", tester.test_password_update),
        ("Duplicate Prevention", tester.test_duplicate_prevention),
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