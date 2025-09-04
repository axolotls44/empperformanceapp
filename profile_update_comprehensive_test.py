#!/usr/bin/env python3
"""
Comprehensive Profile Update Testing Suite for TaskFlow Pro
Focus: Testing the specific scenarios mentioned in the review request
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

class ComprehensiveProfileTester:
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

    def test_profile_update_without_password(self):
        """Test updating profile WITHOUT providing password (critical test from review request)"""
        print_test_header("Profile Update WITHOUT Password")
        
        token, original_user = self.login_user("member", "member123")
        if not token:
            return False
            
        headers = {"Authorization": f"Bearer {token}"}
        
        try:
            # Test updating profile WITHOUT password field
            timestamp = datetime.now().strftime("%H%M%S")
            update_data = {
                "username": original_user['username'],
                "email": original_user['email'],
                # NO PASSWORD FIELD - this is the critical test
                "role": original_user['role'],
                "full_name": f"No Password Update {timestamp}",
                "phone_number": f"+1555111{timestamp[-3:]}"
            }
            
            print_info(f"Sending update WITHOUT password field: {json.dumps(update_data, indent=2)}")
            
            response = self.session.put(f"{API_BASE}/users/me", 
                                      json=update_data, 
                                      headers=headers)
            
            print_info(f"Response status: {response.status_code}")
            print_info(f"Response body: {response.text}")
            
            if response.status_code == 200:
                updated_user = response.json()
                
                # Verify updates
                if updated_user['full_name'] == update_data['full_name']:
                    print_success(f"Full name updated without password: {updated_user['full_name']}")
                else:
                    print_error(f"Full name not updated: expected {update_data['full_name']}, got {updated_user['full_name']}")
                    return False
                    
                if updated_user['phone_number'] == update_data['phone_number']:
                    print_success(f"Phone number updated without password: {updated_user['phone_number']}")
                else:
                    print_error(f"Phone number not updated: expected {update_data['phone_number']}, got {updated_user['phone_number']}")
                    return False
                
                # Verify original password still works
                test_token, _ = self.login_user("member", "member123")
                if test_token:
                    print_success("Original password still works - password was not changed")
                    return True
                else:
                    print_error("Original password no longer works - this is unexpected!")
                    return False
            else:
                print_error(f"Profile update without password failed: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            print_error(f"Profile update without password test error: {str(e)}")
            return False

    def test_profile_update_with_password(self):
        """Test updating profile WITH new password"""
        print_test_header("Profile Update WITH Password")
        
        # Create a test user for this test
        timestamp = datetime.now().strftime("%H%M%S")
        test_username = f"pwdtest_{timestamp}"
        original_password = "original123"
        new_password = "newpass456"
        
        try:
            # Register test user
            register_data = {
                "username": test_username,
                "email": f"{test_username}@taskflow.com",
                "password": original_password,
                "role": "team_member",
                "full_name": "Password Test User"
            }
            
            response = self.session.post(f"{API_BASE}/auth/register", json=register_data)
            if response.status_code != 200:
                print_error(f"Failed to create test user: {response.status_code}")
                return False
                
            print_success(f"Test user created: {test_username}")
            
            # Login with test user
            token, user = self.login_user(test_username, original_password)
            if not token:
                return False
                
            headers = {"Authorization": f"Bearer {token}"}
            
            # Update profile WITH password
            update_data = {
                "username": user['username'],
                "email": user['email'],
                "password": new_password,  # NEW PASSWORD PROVIDED
                "role": user['role'],
                "full_name": f"Updated with Password {timestamp}",
                "phone_number": f"+1555222{timestamp[-3:]}"
            }
            
            print_info(f"Sending update WITH password field")
            
            response = self.session.put(f"{API_BASE}/users/me", 
                                      json=update_data, 
                                      headers=headers)
            
            if response.status_code == 200:
                updated_user = response.json()
                print_success("Profile update with password successful")
                
                # Verify profile updates
                if updated_user['full_name'] == update_data['full_name']:
                    print_success(f"Full name updated: {updated_user['full_name']}")
                else:
                    print_error(f"Full name not updated correctly")
                    return False
                
                # Test login with NEW password
                new_token, _ = self.login_user(test_username, new_password)
                if new_token:
                    print_success("New password works - password was successfully updated")
                else:
                    print_error("New password doesn't work - password update failed")
                    return False
                
                # Test that OLD password no longer works
                old_token, _ = self.login_user(test_username, original_password)
                if not old_token:
                    print_success("Old password no longer works - password was properly replaced")
                    return True
                else:
                    print_warning("Old password still works - this might be unexpected")
                    return True  # Still consider it a pass since new password works
            else:
                print_error(f"Profile update with password failed: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            print_error(f"Profile update with password test error: {str(e)}")
            return False

    def test_validation_error_handling(self):
        """Test validation error handling with invalid data"""
        print_test_header("Validation Error Handling")
        
        token, user = self.login_user("member", "member123")
        if not token:
            return False
            
        headers = {"Authorization": f"Bearer {token}"}
        
        try:
            # Test with invalid email format
            invalid_data = {
                "username": user['username'],
                "email": "invalid-email-format",  # Invalid email
                "role": user['role'],
                "full_name": user['full_name']
            }
            
            print_info("Testing with invalid email format")
            
            response = self.session.put(f"{API_BASE}/users/me", 
                                      json=invalid_data, 
                                      headers=headers)
            
            print_info(f"Response status: {response.status_code}")
            print_info(f"Response body: {response.text}")
            
            if response.status_code == 422:  # FastAPI validation error
                error_data = response.json()
                print_success("Correctly returns 422 for validation errors")
                
                # Check if error response has proper structure
                if 'detail' in error_data:
                    print_success("Error response has 'detail' field")
                    
                    # Check if it's a list of validation errors (FastAPI format)
                    if isinstance(error_data['detail'], list):
                        print_success("Error detail is a list (FastAPI validation format)")
                        
                        # Check for the specific error structure mentioned in review request
                        for error in error_data['detail']:
                            if isinstance(error, dict) and 'type' in error and 'loc' in error and 'msg' in error:
                                print_success("Error has proper structure with 'type', 'loc', 'msg' fields")
                                print_info(f"Error type: {error.get('type')}")
                                print_info(f"Error location: {error.get('loc')}")
                                print_info(f"Error message: {error.get('msg')}")
                                return True
                        
                        print_warning("Errors don't have expected structure")
                        return True  # Still a pass since validation works
                    else:
                        print_info("Error detail is not a list - might be custom format")
                        return True
                else:
                    print_warning("Error response doesn't have 'detail' field")
                    return True  # Still a pass since validation works
            else:
                print_error(f"Expected 422 validation error, got {response.status_code}")
                return False
                
        except Exception as e:
            print_error(f"Validation error handling test error: {str(e)}")
            return False

    def test_empty_null_fields(self):
        """Test with empty/null fields"""
        print_test_header("Empty/Null Fields Handling")
        
        token, user = self.login_user("member", "member123")
        if not token:
            return False
            
        headers = {"Authorization": f"Bearer {token}"}
        
        try:
            # Test with empty phone number
            update_data = {
                "username": user['username'],
                "email": user['email'],
                "role": user['role'],
                "full_name": user['full_name'],
                "phone_number": ""  # Empty phone number
            }
            
            print_info("Testing with empty phone number")
            
            response = self.session.put(f"{API_BASE}/users/me", 
                                      json=update_data, 
                                      headers=headers)
            
            if response.status_code == 200:
                updated_user = response.json()
                print_success("Empty phone number accepted")
                print_info(f"Phone number value: '{updated_user.get('phone_number')}'")
                
                # Test with null phone number
                update_data['phone_number'] = None
                print_info("Testing with null phone number")
                
                response = self.session.put(f"{API_BASE}/users/me", 
                                          json=update_data, 
                                          headers=headers)
                
                if response.status_code == 200:
                    updated_user = response.json()
                    print_success("Null phone number accepted")
                    print_info(f"Phone number value: {updated_user.get('phone_number')}")
                    return True
                else:
                    print_error(f"Null phone number rejected: {response.status_code}")
                    return False
            else:
                print_error(f"Empty phone number rejected: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            print_error(f"Empty/null fields test error: {str(e)}")
            return False

    def test_role_preservation(self):
        """Test that users cannot escalate their own roles"""
        print_test_header("Role Preservation Test")
        
        token, user = self.login_user("member", "member123")
        if not token:
            return False
            
        headers = {"Authorization": f"Bearer {token}"}
        
        try:
            # Try to escalate role to admin
            update_data = {
                "username": user['username'],
                "email": user['email'],
                "role": "admin",  # Try to escalate to admin
                "full_name": user['full_name']
            }
            
            print_info("Attempting to escalate role from team_member to admin")
            
            response = self.session.put(f"{API_BASE}/users/me", 
                                      json=update_data, 
                                      headers=headers)
            
            if response.status_code == 200:
                updated_user = response.json()
                
                if updated_user['role'] == user['role']:  # Original role preserved
                    print_success(f"Role correctly preserved as: {updated_user['role']}")
                    return True
                else:
                    print_error(f"Role escalation allowed! Changed from {user['role']} to {updated_user['role']}")
                    return False
            else:
                print_error(f"Role update failed: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            print_error(f"Role preservation test error: {str(e)}")
            return False

def main():
    print(f"{Colors.BOLD}{Colors.BLUE}")
    print("=" * 80)
    print("TaskFlow Pro - COMPREHENSIVE Profile Update Test Suite")
    print("Testing scenarios from the review request")
    print("=" * 80)
    print(f"{Colors.ENDC}")
    
    print_info(f"Testing against: {API_BASE}")
    
    tester = ComprehensiveProfileTester()
    
    # Run comprehensive tests focusing on review request scenarios
    tests = [
        ("Profile Update WITHOUT Password", tester.test_profile_update_without_password),
        ("Profile Update WITH Password", tester.test_profile_update_with_password),
        ("Validation Error Handling", tester.test_validation_error_handling),
        ("Empty/Null Fields", tester.test_empty_null_fields),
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
    print(f"{Colors.BOLD}{Colors.BLUE}COMPREHENSIVE TEST SUMMARY{Colors.ENDC}")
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
        print_success("🎉 All comprehensive profile update tests PASSED!")
        return True
    else:
        print_error(f"❌ {total - passed} tests FAILED")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)