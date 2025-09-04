#!/usr/bin/env python3
"""
Phone Number Update Testing Suite for TaskFlow Pro
Focus: Intensive testing of phone number update functionality
Based on user report: "I am trying to update phone or whatsapp mobile number unfortunately its not works"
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
    print(f"\n{Colors.BLUE}{Colors.BOLD}{'='*70}{Colors.ENDC}")
    print(f"{Colors.BLUE}{Colors.BOLD}Testing: {test_name}{Colors.ENDC}")
    print(f"{Colors.BLUE}{Colors.BOLD}{'='*70}{Colors.ENDC}")

def print_success(message):
    print(f"{Colors.GREEN}✅ {message}{Colors.ENDC}")

def print_error(message):
    print(f"{Colors.RED}❌ {message}{Colors.ENDC}")

def print_warning(message):
    print(f"{Colors.YELLOW}⚠️  {message}{Colors.ENDC}")

def print_info(message):
    print(f"{Colors.BLUE}ℹ️  {message}{Colors.ENDC}")

class PhoneNumberTester:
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

    def get_current_profile(self, token):
        """Get current user profile"""
        headers = {"Authorization": f"Bearer {token}"}
        try:
            response = self.session.get(f"{API_BASE}/users/me", headers=headers)
            if response.status_code == 200:
                return response.json()
            else:
                print_error(f"Failed to get profile: {response.status_code}")
                return None
        except Exception as e:
            print_error(f"Get profile error: {str(e)}")
            return None

    def update_profile_with_phone(self, token, user_data, phone_number):
        """Update profile with specific phone number"""
        headers = {"Authorization": f"Bearer {token}"}
        
        update_data = {
            "username": user_data['username'],
            "email": user_data['email'],
            "password": "member123",  # Keep existing password
            "role": user_data['role'],
            "full_name": user_data['full_name'],
            "phone_number": phone_number
        }
        
        try:
            response = self.session.put(f"{API_BASE}/users/me", 
                                      json=update_data, 
                                      headers=headers)
            return response
        except Exception as e:
            print_error(f"Update profile error: {str(e)}")
            return None

    def test_phone_number_formats(self):
        """Test various phone number formats"""
        print_test_header("Phone Number Format Testing")
        
        token, user = self.login_user("member", "member123")
        if not token:
            return False
        
        # Test different phone number formats
        phone_formats = [
            "+1234567890",
            "+1-555-123-4567", 
            "+44 20 7946 0958",
            "555-123-4567",
            "(555) 123-4567",
            "+91 98765 43210",
            "+86 138 0013 8000",
            "1234567890"
        ]
        
        success_count = 0
        total_tests = len(phone_formats)
        
        for phone in phone_formats:
            print_info(f"Testing phone format: {phone}")
            
            response = self.update_profile_with_phone(token, user, phone)
            if response and response.status_code == 200:
                updated_user = response.json()
                if updated_user.get('phone_number') == phone:
                    print_success(f"✓ Phone format '{phone}' accepted and saved correctly")
                    success_count += 1
                else:
                    print_error(f"✗ Phone format '{phone}' not saved correctly. Got: {updated_user.get('phone_number')}")
            else:
                status = response.status_code if response else "No response"
                print_error(f"✗ Phone format '{phone}' rejected. Status: {status}")
        
        print_info(f"Phone format test results: {success_count}/{total_tests} formats accepted")
        return success_count > 0  # At least some formats should work

    def test_phone_number_persistence(self):
        """Test that phone numbers are properly saved and retrieved"""
        print_test_header("Phone Number Persistence Testing")
        
        token, user = self.login_user("member", "member123")
        if not token:
            return False
        
        test_phone = "+1555987654321"
        
        # Update with test phone number
        print_info(f"Setting phone number to: {test_phone}")
        response = self.update_profile_with_phone(token, user, test_phone)
        
        if not response or response.status_code != 200:
            print_error("Failed to update phone number")
            return False
        
        updated_user = response.json()
        if updated_user.get('phone_number') != test_phone:
            print_error(f"Phone number not saved correctly in response. Expected: {test_phone}, Got: {updated_user.get('phone_number')}")
            return False
        
        print_success("Phone number saved correctly in update response")
        
        # Verify persistence by getting profile again
        print_info("Verifying phone number persistence...")
        current_profile = self.get_current_profile(token)
        
        if not current_profile:
            print_error("Failed to retrieve current profile")
            return False
        
        if current_profile.get('phone_number') != test_phone:
            print_error(f"Phone number not persisted in database. Expected: {test_phone}, Got: {current_profile.get('phone_number')}")
            return False
        
        print_success("✓ Phone number correctly persisted in database")
        return True

    def test_empty_phone_number(self):
        """Test updating with empty/null phone number"""
        print_test_header("Empty Phone Number Testing")
        
        token, user = self.login_user("member", "member123")
        if not token:
            return False
        
        # Test with empty string
        print_info("Testing with empty string phone number")
        response = self.update_profile_with_phone(token, user, "")
        
        if response and response.status_code == 200:
            updated_user = response.json()
            print_success(f"✓ Empty phone number accepted. Saved as: {repr(updated_user.get('phone_number'))}")
        else:
            print_error("Empty phone number rejected")
            return False
        
        # Test with None/null
        print_info("Testing with null phone number")
        headers = {"Authorization": f"Bearer {token}"}
        update_data = {
            "username": user['username'],
            "email": user['email'],
            "password": "member123",
            "role": user['role'],
            "full_name": user['full_name'],
            "phone_number": None
        }
        
        try:
            response = self.session.put(f"{API_BASE}/users/me", 
                                      json=update_data, 
                                      headers=headers)
            
            if response.status_code == 200:
                updated_user = response.json()
                print_success(f"✓ Null phone number accepted. Saved as: {repr(updated_user.get('phone_number'))}")
                return True
            else:
                print_error(f"Null phone number rejected: {response.status_code}")
                return False
        except Exception as e:
            print_error(f"Error testing null phone number: {str(e)}")
            return False

    def test_role_field_inclusion(self):
        """Test that role field is properly included in updates (the reported fix)"""
        print_test_header("Role Field Inclusion Testing")
        
        token, user = self.login_user("member", "member123")
        if not token:
            return False
        
        original_role = user['role']
        test_phone = "+1555000TEST"
        
        print_info(f"Original user role: {original_role}")
        print_info(f"Testing phone update with role field included")
        
        # Update with role field explicitly included
        response = self.update_profile_with_phone(token, user, test_phone)
        
        if not response or response.status_code != 200:
            print_error(f"Profile update failed: {response.status_code if response else 'No response'}")
            if response:
                print_error(f"Response: {response.text}")
            return False
        
        updated_user = response.json()
        
        # Verify role is preserved
        if updated_user.get('role') != original_role:
            print_error(f"Role changed unexpectedly: {original_role} -> {updated_user.get('role')}")
            return False
        
        # Verify phone number is updated
        if updated_user.get('phone_number') != test_phone:
            print_error(f"Phone number not updated: Expected {test_phone}, Got {updated_user.get('phone_number')}")
            return False
        
        print_success(f"✓ Role preserved correctly: {updated_user.get('role')}")
        print_success(f"✓ Phone number updated correctly: {updated_user.get('phone_number')}")
        
        return True

    def test_complete_profile_with_phone(self):
        """Test updating complete profile including phone number"""
        print_test_header("Complete Profile Update with Phone")
        
        token, user = self.login_user("member", "member123")
        if not token:
            return False
        
        timestamp = datetime.now().strftime("%H%M%S")
        
        # Complete profile update
        update_data = {
            "username": user['username'],  # Keep same to avoid conflicts
            "email": user['email'],        # Keep same to avoid conflicts
            "password": "member123",       # Keep same password
            "role": user['role'],          # Keep original role
            "full_name": f"Updated Member {timestamp}",
            "phone_number": f"+1555{timestamp}"
        }
        
        headers = {"Authorization": f"Bearer {token}"}
        
        try:
            response = self.session.put(f"{API_BASE}/users/me", 
                                      json=update_data, 
                                      headers=headers)
            
            if response.status_code == 200:
                updated_user = response.json()
                
                # Verify all fields
                success = True
                
                if updated_user.get('full_name') != update_data['full_name']:
                    print_error(f"Full name not updated correctly")
                    success = False
                else:
                    print_success(f"✓ Full name updated: {updated_user.get('full_name')}")
                
                if updated_user.get('phone_number') != update_data['phone_number']:
                    print_error(f"Phone number not updated correctly")
                    success = False
                else:
                    print_success(f"✓ Phone number updated: {updated_user.get('phone_number')}")
                
                if updated_user.get('role') != user['role']:
                    print_error(f"Role changed unexpectedly")
                    success = False
                else:
                    print_success(f"✓ Role preserved: {updated_user.get('role')}")
                
                return success
            else:
                print_error(f"Complete profile update failed: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            print_error(f"Complete profile update error: {str(e)}")
            return False

    def test_whatsapp_notification_compatibility(self):
        """Test phone number format compatibility with WhatsApp notifications"""
        print_test_header("WhatsApp Notification Compatibility")
        
        token, user = self.login_user("member", "member123")
        if not token:
            return False
        
        # Test with international format (WhatsApp compatible)
        whatsapp_phone = "+1234567890"
        
        print_info(f"Testing WhatsApp-compatible phone format: {whatsapp_phone}")
        
        response = self.update_profile_with_phone(token, user, whatsapp_phone)
        
        if not response or response.status_code != 200:
            print_error("Failed to set WhatsApp-compatible phone number")
            return False
        
        updated_user = response.json()
        
        if updated_user.get('phone_number') != whatsapp_phone:
            print_error(f"WhatsApp phone format not saved correctly")
            return False
        
        print_success(f"✓ WhatsApp-compatible phone number saved: {updated_user.get('phone_number')}")
        
        # Verify it's retrievable (for notification system)
        current_profile = self.get_current_profile(token)
        if current_profile and current_profile.get('phone_number') == whatsapp_phone:
            print_success("✓ Phone number retrievable for notification system")
            return True
        else:
            print_error("Phone number not retrievable for notification system")
            return False

def main():
    print(f"{Colors.BOLD}{Colors.BLUE}")
    print("=" * 80)
    print("TaskFlow Pro - Phone Number Update Intensive Testing Suite")
    print("Focus: User reported 'phone or whatsapp mobile number update not works'")
    print("=" * 80)
    print(f"{Colors.ENDC}")
    
    print_info(f"Testing against: {API_BASE}")
    
    tester = PhoneNumberTester()
    
    # Run intensive phone number tests
    tests = [
        ("Phone Number Format Support", tester.test_phone_number_formats),
        ("Phone Number Persistence", tester.test_phone_number_persistence),
        ("Empty Phone Number Handling", tester.test_empty_phone_number),
        ("Role Field Inclusion (Fix Verification)", tester.test_role_field_inclusion),
        ("Complete Profile Update with Phone", tester.test_complete_profile_with_phone),
        ("WhatsApp Notification Compatibility", tester.test_whatsapp_notification_compatibility),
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
    print(f"{Colors.BOLD}{Colors.BLUE}PHONE NUMBER UPDATE TEST SUMMARY{Colors.ENDC}")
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
        print_success("🎉 All phone number update tests PASSED!")
        print_success("✅ Phone number update functionality is working correctly")
        return True
    else:
        print_error(f"❌ {total - passed} tests FAILED")
        print_error("❌ Phone number update functionality has issues")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)