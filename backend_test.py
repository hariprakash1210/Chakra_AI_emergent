import requests
import sys
import json
from datetime import datetime, timezone, timedelta
import time

class ChakraAITester:
    def __init__(self, base_url="https://chakra-reminder.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.token = None
        self.user_id = None
        self.tests_run = 0
        self.tests_passed = 0
        self.test_user_email = f"test_user_{int(time.time())}@example.com"
        self.test_user_password = "TestPass123!"

    def log_test(self, name, success, details=""):
        """Log test results"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
            print(f"✅ {name} - PASSED {details}")
        else:
            print(f"❌ {name} - FAILED {details}")
        return success

    def make_request(self, method, endpoint, data=None, expected_status=200):
        """Make HTTP request with proper headers"""
        url = f"{self.api_url}{endpoint}"
        headers = {'Content-Type': 'application/json'}
        
        if self.token:
            headers['Authorization'] = f'Bearer {self.token}'

        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, timeout=10)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers, timeout=10)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=headers, timeout=10)
            elif method == 'DELETE':
                response = requests.delete(url, headers=headers, timeout=10)
            else:
                return False, f"Unsupported method: {method}"

            success = response.status_code == expected_status
            
            if success:
                try:
                    return True, response.json()
                except:
                    return True, response.text
            else:
                error_msg = f"Status: {response.status_code}, Expected: {expected_status}"
                try:
                    error_detail = response.json()
                    error_msg += f", Response: {error_detail}"
                except:
                    error_msg += f", Response: {response.text[:200]}"
                return False, error_msg

        except requests.exceptions.RequestException as e:
            return False, f"Request failed: {str(e)}"

    def test_user_signup(self):
        """Test user registration"""
        signup_data = {
            "email": self.test_user_email,
            "phone": "+1234567890",
            "name": "Test User",
            "password": self.test_user_password,
            "timezone": "UTC"
        }
        
        success, response = self.make_request('POST', '/auth/signup', signup_data, 200)
        
        if success and isinstance(response, dict):
            if 'access_token' in response and 'user' in response:
                self.token = response['access_token']
                self.user_id = response['user']['id']
                return self.log_test("User Signup", True, f"Token received, User ID: {self.user_id}")
            else:
                return self.log_test("User Signup", False, "Missing token or user data in response")
        else:
            return self.log_test("User Signup", False, str(response))

    def test_user_login(self):
        """Test user login with a fresh user"""
        # Create a new user specifically for login test
        login_email = f"login_test_{int(time.time())}@example.com"
        login_password = "LoginTest123!"
        
        # First create the user
        signup_data = {
            "email": login_email,
            "phone": "+1234567891",
            "name": "Login Test User",
            "password": login_password,
            "timezone": "UTC"
        }
        
        signup_success, signup_response = self.make_request('POST', '/auth/signup', signup_data, 200)
        if not signup_success:
            return self.log_test("User Login", False, f"Failed to create user for login test: {signup_response}")
        
        # Now test login
        login_data = {
            "email": login_email,
            "password": login_password
        }
        
        success, response = self.make_request('POST', '/auth/login', login_data, 200)
        
        if success and isinstance(response, dict):
            if 'access_token' in response:
                # Update the token for subsequent tests
                self.token = response['access_token']
                return self.log_test("User Login", True, "Login successful")
            else:
                return self.log_test("User Login", False, "Missing access token")
        else:
            return self.log_test("User Login", False, str(response))

    def test_get_profile(self):
        """Test getting user profile"""
        success, response = self.make_request('GET', '/profile', expected_status=200)
        
        if success and isinstance(response, dict):
            required_fields = ['id', 'email', 'name', 'phone', 'plan', 'timezone']
            missing_fields = [field for field in required_fields if field not in response]
            
            if not missing_fields:
                return self.log_test("Get Profile", True, f"Profile data complete")
            else:
                return self.log_test("Get Profile", False, f"Missing fields: {missing_fields}")
        else:
            return self.log_test("Get Profile", False, str(response))

    def test_create_task(self):
        """Test creating a task"""
        task_data = {
            "title": "Test Task",
            "description": "This is a test task",
            "due_date": (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
        }
        
        success, response = self.make_request('POST', '/tasks', task_data, 200)
        
        if success and isinstance(response, dict):
            if 'id' in response and response.get('title') == task_data['title']:
                self.test_task_id = response['id']
                return self.log_test("Create Task", True, f"Task created with ID: {response['id']}")
            else:
                return self.log_test("Create Task", False, "Invalid task response")
        else:
            return self.log_test("Create Task", False, str(response))

    def test_get_tasks(self):
        """Test getting tasks"""
        success, response = self.make_request('GET', '/tasks', expected_status=200)
        
        if success and isinstance(response, list):
            return self.log_test("Get Tasks", True, f"Retrieved {len(response)} tasks")
        else:
            return self.log_test("Get Tasks", False, str(response))

    def test_update_task(self):
        """Test updating a task"""
        if not hasattr(self, 'test_task_id'):
            return self.log_test("Update Task", False, "No task ID available")
        
        update_data = {"status": "completed"}
        success, response = self.make_request('PUT', f'/tasks/{self.test_task_id}', update_data, 200)
        
        if success and isinstance(response, dict):
            if response.get('status') == 'completed':
                return self.log_test("Update Task", True, "Task status updated to completed")
            else:
                return self.log_test("Update Task", False, f"Status not updated: {response.get('status')}")
        else:
            return self.log_test("Update Task", False, str(response))

    def test_create_reminder(self):
        """Test creating a reminder"""
        reminder_data = {
            "title": "Test Reminder",
            "description": "This is a test reminder",
            "remind_at": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()
        }
        
        success, response = self.make_request('POST', '/reminders', reminder_data, 200)
        
        if success and isinstance(response, dict):
            if 'id' in response and response.get('title') == reminder_data['title']:
                self.test_reminder_id = response['id']
                return self.log_test("Create Reminder", True, f"Reminder created with ID: {response['id']}")
            else:
                return self.log_test("Create Reminder", False, "Invalid reminder response")
        else:
            return self.log_test("Create Reminder", False, str(response))

    def test_get_reminders(self):
        """Test getting reminders"""
        success, response = self.make_request('GET', '/reminders', expected_status=200)
        
        if success and isinstance(response, list):
            return self.log_test("Get Reminders", True, f"Retrieved {len(response)} reminders")
        else:
            return self.log_test("Get Reminders", False, str(response))

    def test_dashboard_stats(self):
        """Test dashboard statistics"""
        success, response = self.make_request('GET', '/dashboard/stats', expected_status=200)
        
        if success and isinstance(response, dict):
            required_fields = ['total_tasks', 'total_reminders', 'pending_tasks', 'completed_tasks_7_days', 'completed_tasks_30_days', 'upcoming_reminders']
            missing_fields = [field for field in required_fields if field not in response]
            
            if not missing_fields:
                return self.log_test("Dashboard Stats", True, f"Stats: {response['total_tasks']} tasks, {response['total_reminders']} reminders")
            else:
                return self.log_test("Dashboard Stats", False, f"Missing fields: {missing_fields}")
        else:
            return self.log_test("Dashboard Stats", False, str(response))

    def test_subscription_packages(self):
        """Test getting subscription packages"""
        success, response = self.make_request('GET', '/subscription/packages', expected_status=200)
        
        if success and isinstance(response, dict):
            if 'free' in response and 'pro' in response:
                return self.log_test("Subscription Packages", True, f"Found {len(response)} packages")
            else:
                return self.log_test("Subscription Packages", False, "Missing free or pro package")
        else:
            return self.log_test("Subscription Packages", False, str(response))

    def test_testimonials(self):
        """Test getting testimonials"""
        success, response = self.make_request('GET', '/testimonials', expected_status=200)
        
        if success and isinstance(response, list):
            return self.log_test("Get Testimonials", True, f"Retrieved {len(response)} testimonials")
        else:
            return self.log_test("Get Testimonials", False, str(response))

    def test_advertisements(self):
        """Test getting advertisements"""
        success, response = self.make_request('GET', '/advertisements', expected_status=200)
        
        if success and isinstance(response, list):
            return self.log_test("Get Advertisements", True, f"Retrieved {len(response)} advertisements")
        else:
            return self.log_test("Get Advertisements", False, str(response))

    def test_delete_task(self):
        """Test deleting a task"""
        if not hasattr(self, 'test_task_id'):
            return self.log_test("Delete Task", False, "No task ID available")
        
        success, response = self.make_request('DELETE', f'/tasks/{self.test_task_id}', expected_status=200)
        
        if success:
            return self.log_test("Delete Task", True, "Task deleted successfully")
        else:
            return self.log_test("Delete Task", False, str(response))

    def run_all_tests(self):
        """Run all backend tests"""
        print("🚀 Starting Chakra AI Backend API Tests")
        print(f"📍 Testing against: {self.base_url}")
        print("=" * 60)

        # Authentication Tests
        print("\n🔐 Authentication Tests")
        if not self.test_user_signup():
            print("❌ Signup failed - stopping tests")
            return False
        
        self.test_user_login()

        # Profile Tests
        print("\n👤 Profile Tests")
        self.test_get_profile()

        # Task Management Tests
        print("\n📋 Task Management Tests")
        self.test_create_task()
        self.test_get_tasks()
        self.test_update_task()

        # Reminder Tests
        print("\n🔔 Reminder Tests")
        self.test_create_reminder()
        self.test_get_reminders()

        # Dashboard Tests
        print("\n📊 Dashboard Tests")
        self.test_dashboard_stats()

        # Subscription Tests
        print("\n💳 Subscription Tests")
        self.test_subscription_packages()

        # Community Tests
        print("\n👥 Community Tests")
        self.test_testimonials()
        self.test_advertisements()

        # Cleanup Tests
        print("\n🧹 Cleanup Tests")
        self.test_delete_task()

        # Final Results
        print("\n" + "=" * 60)
        print(f"📊 Test Results: {self.tests_passed}/{self.tests_run} tests passed")
        
        if self.tests_passed == self.tests_run:
            print("🎉 All tests passed! Backend is working correctly.")
            return True
        else:
            failed_tests = self.tests_run - self.tests_passed
            print(f"⚠️  {failed_tests} test(s) failed. Please check the issues above.")
            return False

def main():
    tester = ChakraAITester()
    success = tester.run_all_tests()
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())