#!/usr/bin/env python3
"""
Backend API Testing Suite for TaskFlow Pro
Focus: Brevo (SendinBlue) Email Service Integration & Enhanced Settings API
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

class ProjectsManagementTester:
    def __init__(self):
        self.session = requests.Session()
        self.admin_token = None
        self.manager_token = None
        self.member_token = None
        self.admin_user = None
        self.manager_user = None
        self.member_user = None
        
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

    def setup_test_users(self):
        """Setup test users for role-based testing"""
        print_test_header("Setting Up Test Users")
        
        # Login with demo accounts
        self.admin_token, self.admin_user = self.login_user("admin", "admin123")
        self.manager_token, self.manager_user = self.login_user("manager", "manager123")
        self.member_token, self.member_user = self.login_user("member", "member123")
        
        if not all([self.admin_token, self.manager_token, self.member_token]):
            print_error("Failed to login with demo accounts")
            return False
            
        print_success("All demo accounts logged in successfully")
        return True

    def test_get_projects_role_based_access(self):
        """Test GET /api/projects with role-based filtering"""
        print_test_header("Role-based Project Access Test")
        
        if not self.setup_test_users():
            return False
        
        success = True
        
        # Test Admin access - should see all projects
        try:
            headers = {"Authorization": f"Bearer {self.admin_token}"}
            response = self.session.get(f"{API_BASE}/projects", headers=headers)
            
            if response.status_code == 200:
                admin_projects = response.json()
                print_success(f"Admin sees {len(admin_projects)} projects (should see all)")
                
                # Verify project structure
                if admin_projects:
                    project = admin_projects[0]
                    required_fields = ['id', 'name', 'description', 'manager_name', 'team_member_names', 'task_count', 'completed_tasks']
                    for field in required_fields:
                        if field not in project:
                            print_error(f"Missing field '{field}' in project response")
                            success = False
                        else:
                            print_success(f"Project has required field: {field}")
                            
                    print_info(f"Sample project: {project['name']} (Manager: {project['manager_name']}, Tasks: {project['task_count']})")
            else:
                print_error(f"Admin project access failed: {response.status_code}")
                success = False
                
        except Exception as e:
            print_error(f"Admin project test error: {str(e)}")
            success = False
        
        # Test Project Manager access - should see only managed projects
        try:
            headers = {"Authorization": f"Bearer {self.manager_token}"}
            response = self.session.get(f"{API_BASE}/projects", headers=headers)
            
            if response.status_code == 200:
                manager_projects = response.json()
                print_success(f"Project Manager sees {len(manager_projects)} projects (only managed ones)")
                
                # Verify all projects are managed by this manager
                for project in manager_projects:
                    if project['manager_id'] != self.manager_user['id']:
                        print_error(f"Project Manager sees project not managed by them: {project['name']}")
                        success = False
                    else:
                        print_success(f"Correctly shows managed project: {project['name']}")
            else:
                print_error(f"Manager project access failed: {response.status_code}")
                success = False
                
        except Exception as e:
            print_error(f"Manager project test error: {str(e)}")
            success = False
        
        # Test Team Member access - should see only assigned projects
        try:
            headers = {"Authorization": f"Bearer {self.member_token}"}
            response = self.session.get(f"{API_BASE}/projects", headers=headers)
            
            if response.status_code == 200:
                member_projects = response.json()
                print_success(f"Team Member sees {len(member_projects)} projects (only assigned ones)")
                
                # Verify all projects have this member in team_members
                for project in member_projects:
                    if self.member_user['id'] not in project['team_members']:
                        print_error(f"Team Member sees project they're not assigned to: {project['name']}")
                        success = False
                    else:
                        print_success(f"Correctly shows assigned project: {project['name']}")
            else:
                print_error(f"Member project access failed: {response.status_code}")
                success = False
                
        except Exception as e:
            print_error(f"Member project test error: {str(e)}")
            success = False
        
        return success

    def test_create_project(self):
        """Test POST /api/projects - Project creation with team member assignment"""
        print_test_header("Project Creation Test")
        
        if not self.setup_test_users():
            return False
        
        success = True
        timestamp = datetime.now().strftime("%H%M%S")
        
        # Test Admin creating project
        try:
            headers = {"Authorization": f"Bearer {self.admin_token}"}
            project_data = {
                "name": f"Test Project Admin {timestamp}",
                "description": "Test project created by admin for role-based testing",
                "deadline": "2024-12-31T23:59:59Z",
                "manager_id": self.manager_user['id']
            }
            
            response = self.session.post(f"{API_BASE}/projects", json=project_data, headers=headers)
            
            if response.status_code == 200:
                created_project = response.json()
                print_success(f"Admin successfully created project: {created_project['name']}")
                print_info(f"Project ID: {created_project['id']}")
                print_info(f"Manager ID: {created_project['manager_id']}")
                
                # Store for later tests
                self.test_project_id = created_project['id']
            else:
                print_error(f"Admin project creation failed: {response.status_code} - {response.text}")
                success = False
                
        except Exception as e:
            print_error(f"Admin project creation error: {str(e)}")
            success = False
        
        # Test Project Manager creating project (should auto-assign as manager)
        try:
            headers = {"Authorization": f"Bearer {self.manager_token}"}
            project_data = {
                "name": f"Test Project Manager {timestamp}",
                "description": "Test project created by project manager",
                "deadline": "2024-12-31T23:59:59Z"
            }
            
            response = self.session.post(f"{API_BASE}/projects", json=project_data, headers=headers)
            
            if response.status_code == 200:
                created_project = response.json()
                print_success(f"Manager successfully created project: {created_project['name']}")
                
                # Verify manager is auto-assigned
                if created_project['manager_id'] == self.manager_user['id']:
                    print_success("Manager correctly auto-assigned as project manager")
                else:
                    print_error(f"Manager not auto-assigned: expected {self.manager_user['id']}, got {created_project['manager_id']}")
                    success = False
            else:
                print_error(f"Manager project creation failed: {response.status_code} - {response.text}")
                success = False
                
        except Exception as e:
            print_error(f"Manager project creation error: {str(e)}")
            success = False
        
        # Test Team Member creating project (should fail)
        try:
            headers = {"Authorization": f"Bearer {self.member_token}"}
            project_data = {
                "name": f"Test Project Member {timestamp}",
                "description": "Test project created by team member (should fail)",
                "deadline": "2024-12-31T23:59:59Z"
            }
            
            response = self.session.post(f"{API_BASE}/projects", json=project_data, headers=headers)
            
            if response.status_code == 403:
                print_success("Team Member correctly blocked from creating projects (403 Forbidden)")
            else:
                print_error(f"Team Member should be blocked from creating projects, got {response.status_code}")
                success = False
                
        except Exception as e:
            print_error(f"Member project creation test error: {str(e)}")
            success = False
        
        return success

    def test_update_project(self):
        """Test PUT /api/projects/{project_id} - Project updates"""
        print_test_header("Project Update Test")
        
        if not hasattr(self, 'test_project_id'):
            print_error("No test project available for update test")
            return False
        
        success = True
        timestamp = datetime.now().strftime("%H%M%S")
        
        # Test Admin updating project
        try:
            headers = {"Authorization": f"Bearer {self.admin_token}"}
            update_data = {
                "name": f"Updated Project Admin {timestamp}",
                "description": "Updated by admin for testing"
            }
            
            response = self.session.put(f"{API_BASE}/projects/{self.test_project_id}", 
                                      json=update_data, headers=headers)
            
            if response.status_code == 200:
                updated_project = response.json()
                print_success(f"Admin successfully updated project: {updated_project['name']}")
                
                # Verify updates
                if updated_project['name'] == update_data['name']:
                    print_success("Project name correctly updated")
                else:
                    print_error(f"Project name not updated correctly")
                    success = False
            else:
                print_error(f"Admin project update failed: {response.status_code} - {response.text}")
                success = False
                
        except Exception as e:
            print_error(f"Admin project update error: {str(e)}")
            success = False
        
        # Test Project Manager updating their own project
        try:
            headers = {"Authorization": f"Bearer {self.manager_token}"}
            update_data = {
                "description": f"Updated by manager {timestamp}"
            }
            
            response = self.session.put(f"{API_BASE}/projects/{self.test_project_id}", 
                                      json=update_data, headers=headers)
            
            if response.status_code == 200:
                print_success("Manager successfully updated their managed project")
            else:
                print_error(f"Manager project update failed: {response.status_code} - {response.text}")
                success = False
                
        except Exception as e:
            print_error(f"Manager project update error: {str(e)}")
            success = False
        
        # Test Team Member updating project (should fail)
        try:
            headers = {"Authorization": f"Bearer {self.member_token}"}
            update_data = {
                "description": "Updated by team member (should fail)"
            }
            
            response = self.session.put(f"{API_BASE}/projects/{self.test_project_id}", 
                                      json=update_data, headers=headers)
            
            if response.status_code == 403:
                print_success("Team Member correctly blocked from updating projects (403 Forbidden)")
            else:
                print_error(f"Team Member should be blocked from updating projects, got {response.status_code}")
                success = False
                
        except Exception as e:
            print_error(f"Member project update test error: {str(e)}")
            success = False
        
        return success

    def test_delete_project(self):
        """Test DELETE /api/projects/{project_id} - Project deletion"""
        print_test_header("Project Deletion Test")
        
        if not hasattr(self, 'test_project_id'):
            print_error("No test project available for deletion test")
            return False
        
        success = True
        
        # Test Team Member deleting project (should fail)
        try:
            headers = {"Authorization": f"Bearer {self.member_token}"}
            response = self.session.delete(f"{API_BASE}/projects/{self.test_project_id}", headers=headers)
            
            if response.status_code == 403:
                print_success("Team Member correctly blocked from deleting projects (403 Forbidden)")
            else:
                print_error(f"Team Member should be blocked from deleting projects, got {response.status_code}")
                success = False
                
        except Exception as e:
            print_error(f"Member project deletion test error: {str(e)}")
            success = False
        
        # Test Project Manager deleting their own project
        try:
            headers = {"Authorization": f"Bearer {self.manager_token}"}
            response = self.session.delete(f"{API_BASE}/projects/{self.test_project_id}", headers=headers)
            
            if response.status_code == 200:
                print_success("Manager successfully deleted their managed project")
                
                # Verify project is deleted
                get_response = self.session.get(f"{API_BASE}/projects/{self.test_project_id}", headers=headers)
                if get_response.status_code == 404:
                    print_success("Project correctly deleted (404 Not Found)")
                else:
                    print_warning(f"Project deletion verification unclear: {get_response.status_code}")
            else:
                print_error(f"Manager project deletion failed: {response.status_code} - {response.text}")
                success = False
                
        except Exception as e:
            print_error(f"Manager project deletion error: {str(e)}")
            success = False
        
        return success

    def test_team_member_management(self):
        """Test team member assignment functionality"""
        print_test_header("Team Member Management Test")
        
        if not self.setup_test_users():
            return False
        
        success = True
        timestamp = datetime.now().strftime("%H%M%S")
        
        # Create a test project first
        try:
            headers = {"Authorization": f"Bearer {self.admin_token}"}
            project_data = {
                "name": f"Team Management Test {timestamp}",
                "description": "Test project for team member management",
                "manager_id": self.manager_user['id']
            }
            
            response = self.session.post(f"{API_BASE}/projects", json=project_data, headers=headers)
            
            if response.status_code == 200:
                test_project = response.json()
                project_id = test_project['id']
                print_success(f"Created test project for team management: {test_project['name']}")
            else:
                print_error(f"Failed to create test project: {response.status_code}")
                return False
                
        except Exception as e:
            print_error(f"Test project creation error: {str(e)}")
            return False
        
        # Test adding team member
        try:
            headers = {"Authorization": f"Bearer {self.manager_token}"}
            response = self.session.put(
                f"{API_BASE}/projects/{project_id}/team-members",
                params={"user_id": self.member_user['id'], "action": "add"},
                headers=headers
            )
            
            if response.status_code == 200:
                print_success("Manager successfully added team member to project")
                
                # Verify team member can now see the project
                member_headers = {"Authorization": f"Bearer {self.member_token}"}
                projects_response = self.session.get(f"{API_BASE}/projects", headers=member_headers)
                
                if projects_response.status_code == 200:
                    member_projects = projects_response.json()
                    project_found = any(p['id'] == project_id for p in member_projects)
                    
                    if project_found:
                        print_success("Team member can now see assigned project")
                    else:
                        print_error("Team member cannot see assigned project")
                        success = False
                else:
                    print_error(f"Failed to verify team member project access: {projects_response.status_code}")
                    success = False
            else:
                print_error(f"Failed to add team member: {response.status_code} - {response.text}")
                success = False
                
        except Exception as e:
            print_error(f"Team member addition error: {str(e)}")
            success = False
        
        # Test removing team member
        try:
            headers = {"Authorization": f"Bearer {self.manager_token}"}
            response = self.session.put(
                f"{API_BASE}/projects/{project_id}/team-members",
                params={"user_id": self.member_user['id'], "action": "remove"},
                headers=headers
            )
            
            if response.status_code == 200:
                print_success("Manager successfully removed team member from project")
            else:
                print_error(f"Failed to remove team member: {response.status_code} - {response.text}")
                success = False
                
        except Exception as e:
            print_error(f"Team member removal error: {str(e)}")
            success = False
        
        # Clean up test project
        try:
            headers = {"Authorization": f"Bearer {self.admin_token}"}
            self.session.delete(f"{API_BASE}/projects/{project_id}", headers=headers)
        except:
            pass  # Ignore cleanup errors
        
        return success

    def test_project_data_enrichment(self):
        """Test that projects return enriched data (task counts, team member names, etc.)"""
        print_test_header("Project Data Enrichment Test")
        
        if not self.setup_test_users():
            return False
        
        success = True
        
        try:
            headers = {"Authorization": f"Bearer {self.admin_token}"}
            response = self.session.get(f"{API_BASE}/projects", headers=headers)
            
            if response.status_code == 200:
                projects = response.json()
                
                if projects:
                    project = projects[0]
                    
                    # Check for enriched fields
                    enriched_fields = {
                        'manager_name': 'Manager name',
                        'team_member_names': 'Team member names',
                        'task_count': 'Task count',
                        'completed_tasks': 'Completed tasks count'
                    }
                    
                    for field, description in enriched_fields.items():
                        if field in project:
                            print_success(f"Project includes {description}: {project[field]}")
                        else:
                            print_error(f"Project missing {description}")
                            success = False
                    
                    # Verify data types
                    if isinstance(project.get('task_count'), int):
                        print_success(f"Task count is integer: {project['task_count']}")
                    else:
                        print_error(f"Task count should be integer, got {type(project.get('task_count'))}")
                        success = False
                    
                    if isinstance(project.get('team_member_names'), list):
                        print_success(f"Team member names is list: {project['team_member_names']}")
                    else:
                        print_error(f"Team member names should be list, got {type(project.get('team_member_names'))}")
                        success = False
                        
                else:
                    print_warning("No projects found to test data enrichment")
            else:
                print_error(f"Failed to get projects for enrichment test: {response.status_code}")
                success = False
                
        except Exception as e:
            print_error(f"Project data enrichment test error: {str(e)}")
            success = False
        
        return success

def main():
    print(f"{Colors.BOLD}{Colors.BLUE}")
    print("=" * 80)
    print("TaskFlow Pro - Comprehensive Projects Management Test Suite")
    print("=" * 80)
    print(f"{Colors.ENDC}")
    
    print_info(f"Testing against: {API_BASE}")
    
    tester = ProjectsManagementTester()
    
    # Run comprehensive tests for projects management with role-based access
    tests = [
        ("Role-based Project Access", tester.test_get_projects_role_based_access),
        ("Project Creation", tester.test_create_project),
        ("Project Updates", tester.test_update_project),
        ("Project Deletion", tester.test_delete_project),
        ("Team Member Management", tester.test_team_member_management),
        ("Project Data Enrichment", tester.test_project_data_enrichment),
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
        print_success("🎉 All projects management tests PASSED!")
        return True
    else:
        print_error(f"❌ {total - passed} tests FAILED")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)