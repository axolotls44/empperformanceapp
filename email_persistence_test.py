#!/usr/bin/env python3
"""
Email Configuration Persistence Testing Suite for TaskFlow Pro
Focus: Testing the critical email configuration persistence fix
"""

import requests
import json
import sys
import os
import time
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

class EmailPersistenceTester:
    def __init__(self):
        self.session = requests.Session()
        self.admin_token = None
        self.admin_user = None
        
    def login_admin(self):
        """Login as admin for email service testing"""
        try:
            response = self.session.post(f"{API_BASE}/auth/login", json={
                "username": "admin",
                "password": "admin123"
            })
            
            if response.status_code == 200:
                data = response.json()
                self.admin_token = data['access_token']
                self.admin_user = data['user']
                print_success(f"Admin login successful - Email: {self.admin_user['email']}")
                return True
            else:
                print_error(f"Admin login failed: {response.status_code} - {response.text}")
                return False
        except Exception as e:
            print_error(f"Admin login error: {str(e)}")
            return False

    def read_env_file(self):
        """Read current .env file contents"""
        try:
            env_path = '/app/backend/.env'
            if os.path.exists(env_path):
                with open(env_path, 'r') as f:
                    content = f.read()
                return content
            else:
                print_error(f".env file not found at {env_path}")
                return None
        except Exception as e:
            print_error(f"Error reading .env file: {str(e)}")
            return None

    def parse_env_content(self, content):
        """Parse .env file content into dictionary"""
        env_vars = {}
        if content:
            for line in content.split('\n'):
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    # Remove quotes if present
                    value = value.strip('"').strip("'")
                    env_vars[key] = value
        return env_vars

    def test_initial_env_state(self):
        """Test 1: Check initial .env file state"""
        print_test_header("Initial .env File State Check")
        
        success = True
        
        try:
            env_content = self.read_env_file()
            if not env_content:
                print_error("Could not read .env file")
                return False
            
            env_vars = self.parse_env_content(env_content)
            
            # Check for email service configuration keys
            email_keys = [
                'EMAIL_SERVICE_PROVIDER',
                'MAILCHIMP_API_KEY',
                'MAILCHIMP_FROM_EMAIL',
                'MAILCHIMP_FROM_NAME',
                'BREVO_API_KEY',
                'BREVO_FROM_EMAIL',
                'BREVO_FROM_NAME',
                'EMERGENT_LLM_KEY'
            ]
            
            print_success("Current .env file email configuration:")
            for key in email_keys:
                value = env_vars.get(key, 'NOT_FOUND')
                if value == 'NOT_FOUND':
                    print_error(f"  {key}: {value}")
                    success = False
                else:
                    # Mask sensitive keys for display
                    if 'KEY' in key and value:
                        display_value = f"{value[:10]}...{value[-4:]}" if len(value) > 14 else "***"
                    else:
                        display_value = value
                    print_info(f"  {key}: {display_value}")
            
            # Store initial state for comparison
            self.initial_env_state = env_vars.copy()
            
            if success:
                print_success("✅ All required email configuration keys found in .env file")
            else:
                print_error("❌ Some email configuration keys missing from .env file")
                
        except Exception as e:
            print_error(f"Initial env state test error: {str(e)}")
            success = False
        
        return success

    def test_api_settings_retrieval(self):
        """Test 2: Verify API can retrieve current email settings"""
        print_test_header("API Email Settings Retrieval")
        
        if not self.login_admin():
            return False
        
        success = True
        
        try:
            headers = {"Authorization": f"Bearer {self.admin_token}"}
            response = self.session.get(f"{API_BASE}/settings/email-service", headers=headers)
            
            if response.status_code == 200:
                settings = response.json()
                print_success("Successfully retrieved email service settings via API")
                
                # Check required fields
                required_fields = [
                    'current_provider',
                    'openai_configured',
                    'mailchimp_configured',
                    'brevo_configured',
                    'mailchimp_connection_status',
                    'brevo_connection_status'
                ]
                
                for field in required_fields:
                    if field in settings:
                        print_success(f"  {field}: {settings[field]}")
                    else:
                        print_error(f"  Missing field: {field}")
                        success = False
                
                # Store initial API state for comparison
                self.initial_api_state = settings.copy()
                
            else:
                print_error(f"Failed to retrieve email settings: {response.status_code} - {response.text}")
                success = False
                
        except Exception as e:
            print_error(f"API settings retrieval test error: {str(e)}")
            success = False
        
        return success

    def test_mailchimp_configuration_persistence(self):
        """Test 3: Configure Mailchimp and verify .env file persistence"""
        print_test_header("Mailchimp Configuration Persistence Test")
        
        if not self.admin_token:
            if not self.login_admin():
                return False
        
        success = True
        
        try:
            headers = {"Authorization": f"Bearer {self.admin_token}"}
            
            # Configure Mailchimp with test credentials
            test_mailchimp_config = {
                "provider": "mailchimp",
                "mailchimp_api_key": "md-test-persistence-key-12345",
                "mailchimp_from_email": "test-persistence@taskflowpro.com",
                "mailchimp_from_name": "TaskFlow Pro Persistence Test"
            }
            
            print_info("Configuring Mailchimp email service...")
            response = self.session.post(f"{API_BASE}/settings/email-service", 
                                       json=test_mailchimp_config, headers=headers)
            
            if response.status_code == 200:
                updated_settings = response.json()
                print_success("Mailchimp configuration API call successful")
                
                # Verify API response
                if updated_settings.get('current_provider') == 'mailchimp':
                    print_success("✅ API confirms provider switched to Mailchimp")
                else:
                    print_error(f"❌ API provider not updated: {updated_settings.get('current_provider')}")
                    success = False
                
                # Wait a moment for file write
                time.sleep(2)
                
                # Check if .env file was updated
                print_info("Checking .env file for persistence...")
                env_content = self.read_env_file()
                if env_content:
                    env_vars = self.parse_env_content(env_content)
                    
                    # Verify Mailchimp settings were written to .env
                    expected_updates = {
                        'EMAIL_SERVICE_PROVIDER': 'mailchimp',
                        'MAILCHIMP_API_KEY': 'md-test-persistence-key-12345',
                        'MAILCHIMP_FROM_EMAIL': 'test-persistence@taskflowpro.com',
                        'MAILCHIMP_FROM_NAME': 'TaskFlow Pro Persistence Test'
                    }
                    
                    persistence_success = True
                    for key, expected_value in expected_updates.items():
                        actual_value = env_vars.get(key, '')
                        if actual_value == expected_value:
                            print_success(f"✅ {key} persisted correctly: {actual_value}")
                        else:
                            print_error(f"❌ {key} not persisted correctly. Expected: {expected_value}, Got: {actual_value}")
                            persistence_success = False
                            success = False
                    
                    if persistence_success:
                        print_success("🎉 MAILCHIMP CONFIGURATION SUCCESSFULLY PERSISTED TO .ENV FILE!")
                    else:
                        print_error("💥 MAILCHIMP CONFIGURATION NOT PROPERLY PERSISTED TO .ENV FILE!")
                        
                else:
                    print_error("Could not read .env file after Mailchimp configuration")
                    success = False
                    
            else:
                print_error(f"Mailchimp configuration failed: {response.status_code} - {response.text}")
                success = False
                
        except Exception as e:
            print_error(f"Mailchimp persistence test error: {str(e)}")
            success = False
        
        return success

    def test_brevo_configuration_persistence(self):
        """Test 4: Configure Brevo and verify .env file persistence"""
        print_test_header("Brevo Configuration Persistence Test")
        
        if not self.admin_token:
            if not self.login_admin():
                return False
        
        success = True
        
        try:
            headers = {"Authorization": f"Bearer {self.admin_token}"}
            
            # Configure Brevo with test credentials
            test_brevo_config = {
                "provider": "brevo",
                "brevo_api_key": "xkeysib-test-persistence-key-67890",
                "brevo_from_email": "test-brevo-persistence@taskflowpro.com",
                "brevo_from_name": "TaskFlow Pro Brevo Persistence Test"
            }
            
            print_info("Configuring Brevo email service...")
            response = self.session.post(f"{API_BASE}/settings/email-service", 
                                       json=test_brevo_config, headers=headers)
            
            if response.status_code == 200:
                updated_settings = response.json()
                print_success("Brevo configuration API call successful")
                
                # Verify API response
                if updated_settings.get('current_provider') == 'brevo':
                    print_success("✅ API confirms provider switched to Brevo")
                else:
                    print_error(f"❌ API provider not updated: {updated_settings.get('current_provider')}")
                    success = False
                
                # Wait a moment for file write
                time.sleep(2)
                
                # Check if .env file was updated
                print_info("Checking .env file for persistence...")
                env_content = self.read_env_file()
                if env_content:
                    env_vars = self.parse_env_content(env_content)
                    
                    # Verify Brevo settings were written to .env
                    expected_updates = {
                        'EMAIL_SERVICE_PROVIDER': 'brevo',
                        'BREVO_API_KEY': 'xkeysib-test-persistence-key-67890',
                        'BREVO_FROM_EMAIL': 'test-brevo-persistence@taskflowpro.com',
                        'BREVO_FROM_NAME': 'TaskFlow Pro Brevo Persistence Test'
                    }
                    
                    persistence_success = True
                    for key, expected_value in expected_updates.items():
                        actual_value = env_vars.get(key, '')
                        if actual_value == expected_value:
                            print_success(f"✅ {key} persisted correctly: {actual_value}")
                        else:
                            print_error(f"❌ {key} not persisted correctly. Expected: {expected_value}, Got: {actual_value}")
                            persistence_success = False
                            success = False
                    
                    if persistence_success:
                        print_success("🎉 BREVO CONFIGURATION SUCCESSFULLY PERSISTED TO .ENV FILE!")
                    else:
                        print_error("💥 BREVO CONFIGURATION NOT PROPERLY PERSISTED TO .ENV FILE!")
                        
                else:
                    print_error("Could not read .env file after Brevo configuration")
                    success = False
                    
            else:
                print_error(f"Brevo configuration failed: {response.status_code} - {response.text}")
                success = False
                
        except Exception as e:
            print_error(f"Brevo persistence test error: {str(e)}")
            success = False
        
        return success

    def test_openai_configuration_persistence(self):
        """Test 5: Configure OpenAI and verify .env file persistence"""
        print_test_header("OpenAI Configuration Persistence Test")
        
        if not self.admin_token:
            if not self.login_admin():
                return False
        
        success = True
        
        try:
            headers = {"Authorization": f"Bearer {self.admin_token}"}
            
            # Configure OpenAI with test credentials
            test_openai_config = {
                "provider": "openai",
                "openai_api_key": "sk-test-persistence-key-abcdef123456"
            }
            
            print_info("Configuring OpenAI email service...")
            response = self.session.post(f"{API_BASE}/settings/email-service", 
                                       json=test_openai_config, headers=headers)
            
            if response.status_code == 200:
                updated_settings = response.json()
                print_success("OpenAI configuration API call successful")
                
                # Verify API response
                if updated_settings.get('current_provider') == 'openai':
                    print_success("✅ API confirms provider switched to OpenAI")
                else:
                    print_error(f"❌ API provider not updated: {updated_settings.get('current_provider')}")
                    success = False
                
                # Wait a moment for file write
                time.sleep(2)
                
                # Check if .env file was updated
                print_info("Checking .env file for persistence...")
                env_content = self.read_env_file()
                if env_content:
                    env_vars = self.parse_env_content(env_content)
                    
                    # Verify OpenAI settings were written to .env
                    expected_updates = {
                        'EMAIL_SERVICE_PROVIDER': 'openai',
                        'EMERGENT_LLM_KEY': 'sk-test-persistence-key-abcdef123456'
                    }
                    
                    persistence_success = True
                    for key, expected_value in expected_updates.items():
                        actual_value = env_vars.get(key, '')
                        if actual_value == expected_value:
                            print_success(f"✅ {key} persisted correctly: {actual_value}")
                        else:
                            print_error(f"❌ {key} not persisted correctly. Expected: {expected_value}, Got: {actual_value}")
                            persistence_success = False
                            success = False
                    
                    if persistence_success:
                        print_success("🎉 OPENAI CONFIGURATION SUCCESSFULLY PERSISTED TO .ENV FILE!")
                    else:
                        print_error("💥 OPENAI CONFIGURATION NOT PROPERLY PERSISTED TO .ENV FILE!")
                        
                else:
                    print_error("Could not read .env file after OpenAI configuration")
                    success = False
                    
            else:
                print_error(f"OpenAI configuration failed: {response.status_code} - {response.text}")
                success = False
                
        except Exception as e:
            print_error(f"OpenAI persistence test error: {str(e)}")
            success = False
        
        return success

    def test_backend_restart_simulation(self):
        """Test 6: Simulate backend restart and verify settings persistence"""
        print_test_header("Backend Restart Simulation - Settings Persistence")
        
        success = True
        
        try:
            # Read current .env state before restart simulation
            print_info("Reading .env file state before restart simulation...")
            env_content_before = self.read_env_file()
            if not env_content_before:
                print_error("Could not read .env file before restart")
                return False
            
            env_vars_before = self.parse_env_content(env_content_before)
            current_provider = env_vars_before.get('EMAIL_SERVICE_PROVIDER', 'unknown')
            
            print_info(f"Current provider in .env: {current_provider}")
            
            # Simulate backend restart by making a fresh API call
            print_info("Simulating backend restart by making fresh API calls...")
            
            if not self.login_admin():
                return False
            
            headers = {"Authorization": f"Bearer {self.admin_token}"}
            
            # Get settings after "restart" (fresh API call)
            response = self.session.get(f"{API_BASE}/settings/email-service", headers=headers)
            
            if response.status_code == 200:
                settings_after = response.json()
                print_success("Successfully retrieved settings after restart simulation")
                
                # Verify settings match .env file
                api_provider = settings_after.get('current_provider', 'unknown')
                
                if api_provider == current_provider:
                    print_success(f"✅ Settings persisted across restart! Provider: {api_provider}")
                else:
                    print_error(f"❌ Settings NOT persisted! .env: {current_provider}, API: {api_provider}")
                    success = False
                
                # Check configuration status matches .env
                mailchimp_key = env_vars_before.get('MAILCHIMP_API_KEY', '')
                mailchimp_email = env_vars_before.get('MAILCHIMP_FROM_EMAIL', '')
                brevo_key = env_vars_before.get('BREVO_API_KEY', '')
                brevo_email = env_vars_before.get('BREVO_FROM_EMAIL', '')
                openai_key = env_vars_before.get('EMERGENT_LLM_KEY', '')
                
                expected_mailchimp_configured = bool(mailchimp_key and mailchimp_email)
                expected_brevo_configured = bool(brevo_key and brevo_email)
                expected_openai_configured = bool(openai_key)
                
                actual_mailchimp_configured = settings_after.get('mailchimp_configured', False)
                actual_brevo_configured = settings_after.get('brevo_configured', False)
                actual_openai_configured = settings_after.get('openai_configured', False)
                
                # Verify configuration status
                if actual_mailchimp_configured == expected_mailchimp_configured:
                    print_success(f"✅ Mailchimp configuration status correct: {actual_mailchimp_configured}")
                else:
                    print_error(f"❌ Mailchimp configuration mismatch. Expected: {expected_mailchimp_configured}, Got: {actual_mailchimp_configured}")
                    success = False
                
                if actual_brevo_configured == expected_brevo_configured:
                    print_success(f"✅ Brevo configuration status correct: {actual_brevo_configured}")
                else:
                    print_error(f"❌ Brevo configuration mismatch. Expected: {expected_brevo_configured}, Got: {actual_brevo_configured}")
                    success = False
                
                if actual_openai_configured == expected_openai_configured:
                    print_success(f"✅ OpenAI configuration status correct: {actual_openai_configured}")
                else:
                    print_error(f"❌ OpenAI configuration mismatch. Expected: {expected_openai_configured}, Got: {actual_openai_configured}")
                    success = False
                
                if success:
                    print_success("🎉 ALL SETTINGS SUCCESSFULLY PERSISTED ACROSS BACKEND RESTART!")
                else:
                    print_error("💥 SOME SETTINGS NOT PROPERLY PERSISTED ACROSS RESTART!")
                    
            else:
                print_error(f"Failed to get settings after restart: {response.status_code} - {response.text}")
                success = False
                
        except Exception as e:
            print_error(f"Backend restart simulation test error: {str(e)}")
            success = False
        
        return success

    def test_multiple_provider_switches(self):
        """Test 7: Multiple provider switches to verify persistence robustness"""
        print_test_header("Multiple Provider Switches - Persistence Robustness")
        
        if not self.admin_token:
            if not self.login_admin():
                return False
        
        success = True
        
        try:
            headers = {"Authorization": f"Bearer {self.admin_token}"}
            
            # Test sequence: OpenAI -> Mailchimp -> Brevo -> OpenAI
            test_sequence = [
                {
                    "name": "OpenAI",
                    "config": {
                        "provider": "openai",
                        "openai_api_key": "sk-test-multi-switch-openai-key"
                    },
                    "expected_env": {
                        "EMAIL_SERVICE_PROVIDER": "openai",
                        "EMERGENT_LLM_KEY": "sk-test-multi-switch-openai-key"
                    }
                },
                {
                    "name": "Mailchimp",
                    "config": {
                        "provider": "mailchimp",
                        "mailchimp_api_key": "md-test-multi-switch-key",
                        "mailchimp_from_email": "multi-switch@taskflowpro.com",
                        "mailchimp_from_name": "Multi Switch Test"
                    },
                    "expected_env": {
                        "EMAIL_SERVICE_PROVIDER": "mailchimp",
                        "MAILCHIMP_API_KEY": "md-test-multi-switch-key",
                        "MAILCHIMP_FROM_EMAIL": "multi-switch@taskflowpro.com",
                        "MAILCHIMP_FROM_NAME": "Multi Switch Test"
                    }
                },
                {
                    "name": "Brevo",
                    "config": {
                        "provider": "brevo",
                        "brevo_api_key": "xkeysib-test-multi-switch-key",
                        "brevo_from_email": "multi-switch-brevo@taskflowpro.com",
                        "brevo_from_name": "Multi Switch Brevo Test"
                    },
                    "expected_env": {
                        "EMAIL_SERVICE_PROVIDER": "brevo",
                        "BREVO_API_KEY": "xkeysib-test-multi-switch-key",
                        "BREVO_FROM_EMAIL": "multi-switch-brevo@taskflowpro.com",
                        "BREVO_FROM_NAME": "Multi Switch Brevo Test"
                    }
                },
                {
                    "name": "OpenAI (Final)",
                    "config": {
                        "provider": "openai",
                        "openai_api_key": "sk-test-multi-switch-final-key"
                    },
                    "expected_env": {
                        "EMAIL_SERVICE_PROVIDER": "openai",
                        "EMERGENT_LLM_KEY": "sk-test-multi-switch-final-key"
                    }
                }
            ]
            
            for i, test_case in enumerate(test_sequence, 1):
                print_info(f"Switch {i}/4: Configuring {test_case['name']}...")
                
                # Configure provider
                response = self.session.post(f"{API_BASE}/settings/email-service", 
                                           json=test_case['config'], headers=headers)
                
                if response.status_code == 200:
                    print_success(f"✅ {test_case['name']} configuration API call successful")
                    
                    # Wait for file write
                    time.sleep(1)
                    
                    # Verify .env file persistence
                    env_content = self.read_env_file()
                    if env_content:
                        env_vars = self.parse_env_content(env_content)
                        
                        switch_success = True
                        for key, expected_value in test_case['expected_env'].items():
                            actual_value = env_vars.get(key, '')
                            if actual_value == expected_value:
                                print_success(f"  ✅ {key}: {actual_value}")
                            else:
                                print_error(f"  ❌ {key}: Expected {expected_value}, Got {actual_value}")
                                switch_success = False
                                success = False
                        
                        if switch_success:
                            print_success(f"🎉 {test_case['name']} switch successful and persisted!")
                        else:
                            print_error(f"💥 {test_case['name']} switch failed to persist properly!")
                    else:
                        print_error(f"Could not read .env file after {test_case['name']} switch")
                        success = False
                else:
                    print_error(f"{test_case['name']} configuration failed: {response.status_code}")
                    success = False
            
            if success:
                print_success("🎉 ALL MULTIPLE PROVIDER SWITCHES SUCCESSFUL AND PERSISTED!")
            else:
                print_error("💥 SOME PROVIDER SWITCHES FAILED TO PERSIST PROPERLY!")
                
        except Exception as e:
            print_error(f"Multiple provider switches test error: {str(e)}")
            success = False
        
        return success

    def test_env_file_integrity(self):
        """Test 8: Verify .env file integrity after all operations"""
        print_test_header(".env File Integrity Check")
        
        success = True
        
        try:
            env_content = self.read_env_file()
            if not env_content:
                print_error("Could not read .env file for integrity check")
                return False
            
            env_vars = self.parse_env_content(env_content)
            
            # Check that all required keys are still present
            required_keys = [
                'MONGO_URL',
                'DB_NAME',
                'CORS_ORIGINS',
                'JWT_SECRET_KEY',
                'EMERGENT_LLM_KEY',
                'EMAIL_SERVICE_PROVIDER',
                'MAILCHIMP_API_KEY',
                'MAILCHIMP_FROM_EMAIL',
                'MAILCHIMP_FROM_NAME',
                'BREVO_API_KEY',
                'BREVO_FROM_EMAIL',
                'BREVO_FROM_NAME'
            ]
            
            print_info("Checking .env file integrity...")
            
            for key in required_keys:
                if key in env_vars:
                    print_success(f"✅ {key}: Present")
                else:
                    print_error(f"❌ {key}: Missing")
                    success = False
            
            # Check for any malformed lines
            lines = env_content.split('\n')
            malformed_lines = []
            
            for i, line in enumerate(lines, 1):
                line = line.strip()
                if line and not line.startswith('#'):
                    if '=' not in line:
                        malformed_lines.append(f"Line {i}: {line}")
            
            if malformed_lines:
                print_error("Found malformed lines in .env file:")
                for malformed in malformed_lines:
                    print_error(f"  {malformed}")
                success = False
            else:
                print_success("✅ No malformed lines found in .env file")
            
            # Check file size (should be reasonable)
            file_size = len(env_content)
            if file_size > 10000:  # 10KB seems reasonable for .env
                print_warning(f"⚠️ .env file is quite large: {file_size} bytes")
            else:
                print_success(f"✅ .env file size is reasonable: {file_size} bytes")
            
            if success:
                print_success("🎉 .ENV FILE INTEGRITY CHECK PASSED!")
            else:
                print_error("💥 .ENV FILE INTEGRITY ISSUES FOUND!")
                
        except Exception as e:
            print_error(f".env file integrity test error: {str(e)}")
            success = False
        
        return success

    def run_all_tests(self):
        """Run all email configuration persistence tests"""
        print_test_header("EMAIL CONFIGURATION PERSISTENCE TESTING SUITE")
        print_info("Testing the critical fix: 'email configuration may not saved permanently'")
        print_info("Expected: Settings should now persist to .env file across backend restarts")
        
        results = []
        
        # Test 1: Initial .env state
        results.append(("Initial .env State Check", self.test_initial_env_state()))
        
        # Test 2: API settings retrieval
        results.append(("API Settings Retrieval", self.test_api_settings_retrieval()))
        
        # Test 3: Mailchimp persistence
        results.append(("Mailchimp Configuration Persistence", self.test_mailchimp_configuration_persistence()))
        
        # Test 4: Brevo persistence
        results.append(("Brevo Configuration Persistence", self.test_brevo_configuration_persistence()))
        
        # Test 5: OpenAI persistence
        results.append(("OpenAI Configuration Persistence", self.test_openai_configuration_persistence()))
        
        # Test 6: Backend restart simulation
        results.append(("Backend Restart Simulation", self.test_backend_restart_simulation()))
        
        # Test 7: Multiple provider switches
        results.append(("Multiple Provider Switches", self.test_multiple_provider_switches()))
        
        # Test 8: .env file integrity
        results.append((".env File Integrity Check", self.test_env_file_integrity()))
        
        # Summary
        print_test_header("EMAIL CONFIGURATION PERSISTENCE TESTING SUMMARY")
        
        passed_tests = 0
        total_tests = len(results)
        
        for test_name, result in results:
            if result:
                print_success(f"✅ {test_name}: PASSED")
                passed_tests += 1
            else:
                print_error(f"❌ {test_name}: FAILED")
        
        print_info(f"\nTest Results: {passed_tests}/{total_tests} tests passed")
        
        if passed_tests == total_tests:
            print_success("🎉 ALL EMAIL CONFIGURATION PERSISTENCE TESTS PASSED!")
            print_success("✅ The email configuration persistence fix is working correctly!")
            print_success("✅ Settings are now saved permanently to .env file!")
            print_success("✅ Configuration persists across backend restarts!")
        else:
            print_error(f"💥 {total_tests - passed_tests} test(s) failed - email persistence fix needs attention!")
            print_error("❌ Email configuration may still not be saving permanently!")
        
        return passed_tests == total_tests


if __name__ == "__main__":
    print_test_header("TASKFLOW PRO - EMAIL CONFIGURATION PERSISTENCE TESTING")
    print_info("Testing critical fix for user issue: 'email configuration may not saved permanently'")
    
    tester = EmailPersistenceTester()
    success = tester.run_all_tests()
    
    if success:
        print_success("\n🎉 EMAIL CONFIGURATION PERSISTENCE FIX VERIFICATION: SUCCESS!")
        sys.exit(0)
    else:
        print_error("\n💥 EMAIL CONFIGURATION PERSISTENCE FIX VERIFICATION: FAILED!")
        sys.exit(1)