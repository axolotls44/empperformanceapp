#!/usr/bin/env python3
"""
JWT Authentication Testing Suite for TaskFlow Pro
Focus: Testing JWT token generation, validation, and API access issues causing 401 errors
"""

import requests
import json
import sys
from datetime import datetime, timedelta
import os
from dotenv import load_dotenv
import jwt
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

class JWTAuthenticationTester:
    def __init__(self):
        self.session = requests.Session()
        self.demo_users = [
            {"username": "admin", "password": "admin123", "role": "admin"},
            {"username": "manager", "password": "manager123", "role": "project_manager"},
            {"username": "member", "password": "member123", "role": "team_member"},
            {"username": "sudhakar", "password": "sudhakar123", "role": "team_member"}
        ]
        self.tokens = {}
        self.users = {}
        
    def test_login_api_all_demo_users(self):
        """Test login API with all demo users to verify JWT token generation"""
        print_test_header("Login API - JWT Token Generation Test")
        
        success = True
        
        for user_creds in self.demo_users:
            username = user_creds["username"]
            password = user_creds["password"]
            expected_role = user_creds["role"]
            
            try:
                print_info(f"Testing login for {username}...")
                
                response = self.session.post(f"{API_BASE}/auth/login", json={
                    "username": username,
                    "password": password
                })
                
                if response.status_code == 200:
                    data = response.json()
                    
                    # Verify response structure
                    required_fields = ['access_token', 'token_type', 'user']
                    for field in required_fields:
                        if field not in data:
                            print_error(f"Login response missing field: {field}")
                            success = False
                            continue
                    
                    # Store token and user data
                    token = data['access_token']
                    user = data['user']
                    self.tokens[username] = token
                    self.users[username] = user
                    
                    print_success(f"Login successful for {username}")
                    print_info(f"  Role: {user.get('role')}")
                    print_info(f"  Token type: {data.get('token_type')}")
                    print_info(f"  Token length: {len(token)} characters")
                    
                    # Verify user role matches expected
                    if user.get('role') == expected_role:
                        print_success(f"  Correct role: {expected_role}")
                    else:
                        print_error(f"  Role mismatch: expected {expected_role}, got {user.get('role')}")
                        success = False
                    
                    # Basic JWT token validation
                    try:
                        # Decode without verification to check structure
                        decoded_header = jwt.get_unverified_header(token)
                        decoded_payload = jwt.decode(token, options={"verify_signature": False})
                        
                        print_success(f"  JWT token structure valid")
                        print_info(f"  Algorithm: {decoded_header.get('alg')}")
                        print_info(f"  Subject: {decoded_payload.get('sub')}")
                        
                        # Check expiration
                        exp = decoded_payload.get('exp')
                        if exp:
                            exp_time = datetime.fromtimestamp(exp)
                            now = datetime.now()
                            if exp_time > now:
                                time_left = exp_time - now
                                print_success(f"  Token valid for: {time_left}")
                            else:
                                print_error(f"  Token expired at: {exp_time}")
                                success = False
                        else:
                            print_warning(f"  No expiration time in token")
                            
                    except Exception as e:
                        print_error(f"  JWT token validation failed: {str(e)}")
                        success = False
                        
                else:
                    print_error(f"Login failed for {username}: {response.status_code} - {response.text}")
                    success = False
                    
            except Exception as e:
                print_error(f"Login error for {username}: {str(e)}")
                success = False
        
        return success
    
    def test_api_endpoints_with_valid_tokens(self):
        """Test API endpoints that were showing 401 errors with valid tokens"""
        print_test_header("API Endpoints - Valid Token Authentication Test")
        
        if not self.tokens:
            print_error("No tokens available. Run login test first.")
            return False
        
        success = True
        
        # Test endpoints that were showing 401 errors
        test_endpoints = [
            {"endpoint": "/dashboard/stats", "method": "GET", "roles": ["admin", "manager", "member"]},
            {"endpoint": "/users", "method": "GET", "roles": ["admin"]},
            {"endpoint": "/projects", "method": "GET", "roles": ["admin", "manager", "member"]},
            {"endpoint": "/tasks", "method": "GET", "roles": ["admin", "manager", "member"]},
            {"endpoint": "/users/me", "method": "GET", "roles": ["admin", "manager", "member"]}
        ]
        
        for endpoint_info in test_endpoints:
            endpoint = endpoint_info["endpoint"]
            method = endpoint_info["method"]
            allowed_roles = endpoint_info["roles"]
            
            print_info(f"\nTesting {method} {endpoint}")
            
            for username, token in self.tokens.items():
                user = self.users[username]
                user_role = user.get('role')
                
                # Map role names
                role_mapping = {
                    "admin": "admin",
                    "project_manager": "manager", 
                    "team_member": "member"
                }
                mapped_role = role_mapping.get(user_role, user_role)
                
                try:
                    headers = {"Authorization": f"Bearer {token}"}
                    
                    if method == "GET":
                        response = self.session.get(f"{API_BASE}{endpoint}", headers=headers)
                    else:
                        continue  # Only testing GET for now
                    
                    if mapped_role in allowed_roles:
                        # Should succeed
                        if response.status_code == 200:
                            print_success(f"  {username} ({user_role}): 200 OK ✅")
                            
                            # Verify response has data
                            try:
                                data = response.json()
                                if isinstance(data, list):
                                    print_info(f"    Response: {len(data)} items")
                                elif isinstance(data, dict):
                                    print_info(f"    Response: {len(data)} fields")
                                else:
                                    print_info(f"    Response type: {type(data)}")
                            except:
                                print_info(f"    Response length: {len(response.text)} chars")
                                
                        elif response.status_code == 401:
                            print_error(f"  {username} ({user_role}): 401 UNAUTHORIZED ❌ (Should have access)")
                            print_error(f"    Response: {response.text}")
                            success = False
                        else:
                            print_warning(f"  {username} ({user_role}): {response.status_code} - {response.text}")
                    else:
                        # Should be forbidden
                        if response.status_code == 403:
                            print_success(f"  {username} ({user_role}): 403 FORBIDDEN ✅ (Correctly blocked)")
                        elif response.status_code == 401:
                            print_error(f"  {username} ({user_role}): 401 UNAUTHORIZED ❌ (Token issue)")
                            success = False
                        else:
                            print_warning(f"  {username} ({user_role}): {response.status_code} (Unexpected)")
                            
                except Exception as e:
                    print_error(f"  {username} ({user_role}): Error - {str(e)}")
                    success = False
        
        return success
    
    def test_token_expiration_handling(self):
        """Test how the system handles expired tokens"""
        print_test_header("Token Expiration - Handling Test")
        
        success = True
        
        try:
            # Create a token that's already expired
            import jwt
            from datetime import datetime, timedelta
            
            # Use a dummy secret (won't match server, but tests client handling)
            expired_payload = {
                "sub": "test-user-id",
                "exp": datetime.utcnow() - timedelta(hours=1)  # Expired 1 hour ago
            }
            
            expired_token = jwt.encode(expired_payload, "dummy-secret", algorithm="HS256")
            
            print_info(f"Testing with expired token...")
            
            headers = {"Authorization": f"Bearer {expired_token}"}
            response = self.session.get(f"{API_BASE}/dashboard/stats", headers=headers)
            
            if response.status_code == 401:
                print_success("Expired token correctly rejected with 401")
                
                # Check error message
                try:
                    error_data = response.json()
                    if "detail" in error_data:
                        print_info(f"Error message: {error_data['detail']}")
                except:
                    print_info(f"Error response: {response.text}")
            else:
                print_error(f"Expired token handling unexpected: {response.status_code}")
                success = False
                
        except Exception as e:
            print_error(f"Token expiration test error: {str(e)}")
            success = False
        
        return success
    
    def test_invalid_token_handling(self):
        """Test how the system handles invalid/malformed tokens"""
        print_test_header("Invalid Token - Handling Test")
        
        success = True
        
        invalid_tokens = [
            "invalid-token",
            "Bearer invalid-token",
            "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9.invalid",
            "",
            "null"
        ]
        
        for invalid_token in invalid_tokens:
            try:
                print_info(f"Testing invalid token: '{invalid_token[:20]}...'")
                
                headers = {"Authorization": f"Bearer {invalid_token}"}
                response = self.session.get(f"{API_BASE}/dashboard/stats", headers=headers)
                
                if response.status_code == 401:
                    print_success(f"  Invalid token correctly rejected with 401")
                else:
                    print_error(f"  Invalid token handling unexpected: {response.status_code}")
                    success = False
                    
            except Exception as e:
                print_error(f"Invalid token test error: {str(e)}")
                success = False
        
        return success
    
    def test_no_token_handling(self):
        """Test API access without any authentication token"""
        print_test_header("No Token - Authentication Required Test")
        
        success = True
        
        protected_endpoints = [
            "/dashboard/stats",
            "/users", 
            "/projects",
            "/tasks",
            "/users/me"
        ]
        
        for endpoint in protected_endpoints:
            try:
                print_info(f"Testing {endpoint} without token...")
                
                # No Authorization header
                response = self.session.get(f"{API_BASE}{endpoint}")
                
                if response.status_code == 401:
                    print_success(f"  Correctly requires authentication (401)")
                elif response.status_code == 403:
                    print_success(f"  Correctly blocked access (403)")
                else:
                    print_error(f"  Should require authentication, got {response.status_code}")
                    success = False
                    
            except Exception as e:
                print_error(f"No token test error for {endpoint}: {str(e)}")
                success = False
        
        return success
    
    def test_token_refresh_scenario(self):
        """Test if tokens need to be refreshed for the reported issue"""
        print_test_header("Token Refresh - Current Session Test")
        
        if not self.tokens:
            print_error("No tokens available. Run login test first.")
            return False
        
        success = True
        
        # Test with admin token on the specific endpoints mentioned in the issue
        admin_token = self.tokens.get('admin')
        if not admin_token:
            print_error("No admin token available")
            return False
        
        problem_endpoints = [
            "/dashboard/stats",
            "/users",
            "/projects", 
            "/tasks"
        ]
        
        print_info("Testing endpoints that were showing 401 errors...")
        
        for endpoint in problem_endpoints:
            try:
                headers = {"Authorization": f"Bearer {admin_token}"}
                response = self.session.get(f"{API_BASE}{endpoint}", headers=headers)
                
                print_info(f"GET {endpoint}: {response.status_code}")
                
                if response.status_code == 200:
                    print_success(f"  ✅ {endpoint} - Working correctly")
                elif response.status_code == 401:
                    print_error(f"  ❌ {endpoint} - 401 UNAUTHORIZED (Issue confirmed)")
                    
                    # Try to get more details about the error
                    try:
                        error_data = response.json()
                        print_error(f"    Error details: {error_data}")
                    except:
                        print_error(f"    Error response: {response.text}")
                    
                    success = False
                else:
                    print_warning(f"  ⚠️  {endpoint} - {response.status_code}: {response.text}")
                    
            except Exception as e:
                print_error(f"Endpoint test error for {endpoint}: {str(e)}")
                success = False
        
        return success
    
    def test_sudhakar_specific_scenario(self):
        """Test the specific scenario mentioned in the review request with sudhakar user"""
        print_test_header("Sudhakar User - Specific Scenario Test")
        
        sudhakar_token = self.tokens.get('sudhakar')
        if not sudhakar_token:
            print_error("Sudhakar token not available")
            return False
        
        success = True
        
        try:
            print_info("Testing sudhakar user access to key endpoints...")
            
            headers = {"Authorization": f"Bearer {sudhakar_token}"}
            
            # Test endpoints sudhakar should have access to
            member_endpoints = [
                "/dashboard/stats",
                "/projects", 
                "/tasks",
                "/users/me"
            ]
            
            for endpoint in member_endpoints:
                response = self.session.get(f"{API_BASE}{endpoint}", headers=headers)
                
                print_info(f"GET {endpoint}: {response.status_code}")
                
                if response.status_code == 200:
                    print_success(f"  ✅ {endpoint} - Sudhakar has access")
                    
                    # Get some details about the response
                    try:
                        data = response.json()
                        if endpoint == "/users/me":
                            print_info(f"    User: {data.get('username')} ({data.get('role')})")
                            print_info(f"    Email: {data.get('email')}")
                            print_info(f"    Phone: {data.get('phone_number')}")
                        elif isinstance(data, list):
                            print_info(f"    Retrieved {len(data)} items")
                        elif isinstance(data, dict):
                            print_info(f"    Retrieved data with {len(data)} fields")
                    except:
                        pass
                        
                elif response.status_code == 401:
                    print_error(f"  ❌ {endpoint} - 401 UNAUTHORIZED (Issue confirmed for sudhakar)")
                    success = False
                else:
                    print_warning(f"  ⚠️  {endpoint} - {response.status_code}")
            
            # Test endpoint sudhakar should NOT have access to
            admin_endpoint = "/users"
            response = self.session.get(f"{API_BASE}{admin_endpoint}", headers=headers)
            
            if response.status_code == 403:
                print_success(f"  ✅ {admin_endpoint} - Correctly blocked (403 Forbidden)")
            elif response.status_code == 401:
                print_error(f"  ❌ {admin_endpoint} - 401 UNAUTHORIZED (Token issue, not permission issue)")
                success = False
            else:
                print_warning(f"  ⚠️  {admin_endpoint} - {response.status_code}")
                
        except Exception as e:
            print_error(f"Sudhakar scenario test error: {str(e)}")
            success = False
        
        return success

def main():
    """Run all JWT authentication tests"""
    print(f"{Colors.BLUE}{Colors.BOLD}")
    print("=" * 80)
    print("JWT AUTHENTICATION TESTING SUITE")
    print("TaskFlow Pro - Diagnosing 401 Unauthorized Errors")
    print("=" * 80)
    print(f"{Colors.ENDC}")
    
    tester = JWTAuthenticationTester()
    
    # Run all tests
    tests = [
        ("Login API & JWT Token Generation", tester.test_login_api_all_demo_users),
        ("API Endpoints with Valid Tokens", tester.test_api_endpoints_with_valid_tokens),
        ("Token Expiration Handling", tester.test_token_expiration_handling),
        ("Invalid Token Handling", tester.test_invalid_token_handling),
        ("No Token Authentication", tester.test_no_token_handling),
        ("Current Session Token Test", tester.test_token_refresh_scenario),
        ("Sudhakar User Scenario", tester.test_sudhakar_specific_scenario)
    ]
    
    results = []
    
    for test_name, test_func in tests:
        print(f"\n{Colors.YELLOW}{'='*60}{Colors.ENDC}")
        print(f"{Colors.YELLOW}Running: {test_name}{Colors.ENDC}")
        print(f"{Colors.YELLOW}{'='*60}{Colors.ENDC}")
        
        try:
            result = test_func()
            results.append((test_name, result))
            
            if result:
                print_success(f"✅ {test_name} - PASSED")
            else:
                print_error(f"❌ {test_name} - FAILED")
                
        except Exception as e:
            print_error(f"❌ {test_name} - ERROR: {str(e)}")
            results.append((test_name, False))
    
    # Summary
    print(f"\n{Colors.BLUE}{Colors.BOLD}")
    print("=" * 80)
    print("TEST SUMMARY")
    print("=" * 80)
    print(f"{Colors.ENDC}")
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASSED" if result else "❌ FAILED"
        color = Colors.GREEN if result else Colors.RED
        print(f"{color}{status}{Colors.ENDC} - {test_name}")
    
    print(f"\n{Colors.BLUE}Overall Result: {passed}/{total} tests passed{Colors.ENDC}")
    
    if passed == total:
        print(f"{Colors.GREEN}🎉 All JWT authentication tests passed!{Colors.ENDC}")
        return True
    else:
        print(f"{Colors.RED}⚠️  {total - passed} JWT authentication tests failed{Colors.ENDC}")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)