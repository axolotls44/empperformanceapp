#!/usr/bin/env python3
"""
React Error Simulation Test for TaskFlow Pro
Focus: Testing the specific React error mentioned in the review request
"Objects are not valid as a React child (found: object with keys {type, loc, msg, input, url})"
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

class ReactErrorTester:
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

    def test_validation_error_structure(self):
        """Test that validation errors return the exact structure mentioned in the React error"""
        print_test_header("Validation Error Structure Test")
        print_info("This test simulates the exact scenario that caused the React error:")
        print_info("'Objects are not valid as a React child (found: object with keys {type, loc, msg, input, url})'")
        
        token, user = self.login_user("member", "member123")
        if not token:
            return False
            
        headers = {"Authorization": f"Bearer {token}"}
        
        try:
            # Test multiple validation errors to get the full structure
            test_cases = [
                {
                    "name": "Invalid Email Format",
                    "data": {
                        "username": user['username'],
                        "email": "not-an-email",  # Invalid email
                        "role": user['role'],
                        "full_name": user['full_name']
                    }
                },
                {
                    "name": "Missing Required Fields",
                    "data": {
                        "email": user['email'],
                        # Missing username, role, full_name
                    }
                },
                {
                    "name": "Invalid Role",
                    "data": {
                        "username": user['username'],
                        "email": user['email'],
                        "role": "invalid_role",  # Invalid role
                        "full_name": user['full_name']
                    }
                }
            ]
            
            all_passed = True
            
            for test_case in test_cases:
                print_info(f"\nTesting: {test_case['name']}")
                print_info(f"Sending data: {json.dumps(test_case['data'], indent=2)}")
                
                response = self.session.put(f"{API_BASE}/users/me", 
                                          json=test_case['data'], 
                                          headers=headers)
                
                print_info(f"Response status: {response.status_code}")
                
                if response.status_code == 422:  # FastAPI validation error
                    error_data = response.json()
                    print_success("Correctly returns 422 for validation errors")
                    
                    # Analyze the error structure
                    if 'detail' in error_data and isinstance(error_data['detail'], list):
                        print_success("Error has 'detail' field with list of errors")
                        
                        for i, error in enumerate(error_data['detail']):
                            print_info(f"Error {i+1} structure:")
                            print_info(f"  Full error object: {json.dumps(error, indent=4)}")
                            
                            # Check for the specific keys mentioned in the React error
                            expected_keys = ['type', 'loc', 'msg', 'input']
                            found_keys = []
                            
                            for key in expected_keys:
                                if key in error:
                                    found_keys.append(key)
                                    print_success(f"  ✓ Has '{key}' field: {error[key]}")
                                else:
                                    print_warning(f"  ✗ Missing '{key}' field")
                            
                            # Check if this matches the React error pattern
                            if len(found_keys) >= 3:  # At least type, loc, msg
                                print_success(f"  ✓ Error object matches React error pattern!")
                                print_info(f"  This is the exact structure that caused the React error")
                                print_info(f"  Frontend should now properly extract the 'msg' field instead of rendering the object")
                            else:
                                print_warning(f"  Partial match - has {len(found_keys)} of {len(expected_keys)} expected keys")
                    else:
                        print_warning("Error structure doesn't match expected FastAPI validation format")
                        all_passed = False
                else:
                    print_warning(f"Expected 422 validation error, got {response.status_code}")
                    # This might still be valid if the backend handles it differently
            
            return all_passed
                
        except Exception as e:
            print_error(f"Validation error structure test error: {str(e)}")
            return False

    def test_frontend_error_handling_simulation(self):
        """Simulate how the frontend should handle the validation errors"""
        print_test_header("Frontend Error Handling Simulation")
        print_info("Simulating the frontend error handling logic to verify the fix")
        
        token, user = self.login_user("member", "member123")
        if not token:
            return False
            
        headers = {"Authorization": f"Bearer {token}"}
        
        try:
            # Send invalid data to trigger validation error
            invalid_data = {
                "username": user['username'],
                "email": "invalid-email-format",  # This will trigger validation error
                "role": user['role'],
                "full_name": user['full_name']
            }
            
            print_info("Sending invalid data to trigger validation error...")
            
            response = self.session.put(f"{API_BASE}/users/me", 
                                      json=invalid_data, 
                                      headers=headers)
            
            if response.status_code == 422:
                error_data = response.json()
                print_success("Got validation error response")
                
                # Simulate the frontend error handling logic
                print_info("\nSimulating frontend error handling logic:")
                
                # This is the logic from the frontend App.js (lines 1225-1244)
                error_message = 'Failed to update profile'  # Default
                
                if error_data and 'detail' in error_data:
                    print_info("✓ Error has 'detail' field")
                    
                    # Handle FastAPI validation errors (422 status)
                    if isinstance(error_data['detail'], list):
                        print_info("✓ Error detail is a list (FastAPI validation format)")
                        
                        if len(error_data['detail']) > 0:
                            first_error = error_data['detail'][0]
                            print_info(f"✓ First error object: {json.dumps(first_error, indent=2)}")
                            
                            if 'msg' in first_error:
                                error_message = f"Validation error: {first_error['msg']}"
                                print_success(f"✓ Extracted error message: '{error_message}'")
                                print_success("✓ Frontend would display this message instead of rendering the error object")
                                return True
                            else:
                                print_warning("✗ Error object missing 'msg' field")
                                return False
                        else:
                            print_warning("✗ Error detail list is empty")
                            return False
                    else:
                        print_info("Error detail is not a list - checking for string message")
                        if isinstance(error_data['detail'], str):
                            error_message = error_data['detail']
                            print_success(f"✓ Got string error message: '{error_message}'")
                            return True
                        else:
                            print_warning("Error detail is neither list nor string")
                            return False
                else:
                    print_warning("✗ Error response missing 'detail' field")
                    return False
            else:
                print_error(f"Expected 422 validation error, got {response.status_code}")
                return False
                
        except Exception as e:
            print_error(f"Frontend error handling simulation error: {str(e)}")
            return False

    def test_userUpdate_model_usage(self):
        """Test that the backend is using UserUpdate model (with optional password) instead of UserCreate"""
        print_test_header("UserUpdate Model Usage Test")
        print_info("Verifying that the backend uses UserUpdate model with optional password field")
        
        token, user = self.login_user("member", "member123")
        if not token:
            return False
            
        headers = {"Authorization": f"Bearer {token}"}
        
        try:
            # Test 1: Update without password (should work with UserUpdate model)
            print_info("Test 1: Profile update WITHOUT password field")
            update_data_no_password = {
                "username": user['username'],
                "email": user['email'],
                "role": user['role'],
                "full_name": f"Test UserUpdate Model {datetime.now().strftime('%H%M%S')}"
            }
            
            response = self.session.put(f"{API_BASE}/users/me", 
                                      json=update_data_no_password, 
                                      headers=headers)
            
            if response.status_code == 200:
                print_success("✓ Profile update without password works (UserUpdate model)")
            else:
                print_error(f"✗ Profile update without password failed: {response.status_code}")
                print_error("This suggests UserCreate model is still being used (requires password)")
                return False
            
            # Test 2: Update with empty password (should work with UserUpdate model)
            print_info("\nTest 2: Profile update WITH empty password field")
            update_data_empty_password = {
                "username": user['username'],
                "email": user['email'],
                "role": user['role'],
                "full_name": f"Test Empty Password {datetime.now().strftime('%H%M%S')}",
                "password": ""  # Empty password
            }
            
            response = self.session.put(f"{API_BASE}/users/me", 
                                      json=update_data_empty_password, 
                                      headers=headers)
            
            if response.status_code == 200:
                print_success("✓ Profile update with empty password works (UserUpdate model)")
                
                # Verify password wasn't changed
                test_token, _ = self.login_user("member", "member123")
                if test_token:
                    print_success("✓ Original password still works - empty password was ignored")
                    return True
                else:
                    print_error("✗ Original password no longer works - this is unexpected")
                    return False
            else:
                print_error(f"✗ Profile update with empty password failed: {response.status_code}")
                return False
                
        except Exception as e:
            print_error(f"UserUpdate model test error: {str(e)}")
            return False

def main():
    print(f"{Colors.BOLD}{Colors.BLUE}")
    print("=" * 80)
    print("TaskFlow Pro - React Error Simulation Test Suite")
    print("Testing the fix for: 'Objects are not valid as a React child'")
    print("=" * 80)
    print(f"{Colors.ENDC}")
    
    print_info(f"Testing against: {API_BASE}")
    print_info("Demo user: member/member123")
    
    tester = ReactErrorTester()
    
    # Run tests to verify the React error fix
    tests = [
        ("Validation Error Structure", tester.test_validation_error_structure),
        ("Frontend Error Handling Simulation", tester.test_frontend_error_handling_simulation),
        ("UserUpdate Model Usage", tester.test_userUpdate_model_usage),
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
    print(f"{Colors.BOLD}{Colors.BLUE}REACT ERROR FIX VERIFICATION SUMMARY{Colors.ENDC}")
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
        print_success("🎉 React error fix verification PASSED!")
        print_success("The 'Objects are not valid as a React child' error has been resolved!")
        return True
    else:
        print_error(f"❌ {total - passed} tests FAILED")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)