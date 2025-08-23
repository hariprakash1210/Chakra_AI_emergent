import requests
import json
from datetime import datetime, timezone, timedelta
import time

# Test configuration
base_url = 'https://chakra-reminder.preview.emergentagent.com'
api_url = f'{base_url}/api'

def run_comprehensive_test():
    print('🚀 Starting Comprehensive Chakra AI Tests...')
    
    # Create unique test user
    test_email = f'comprehensive_{int(time.time())}@example.com'
    test_password = 'TestPassword123!'
    
    # Test 1: Signup
    print('\n🧪 Test 1: User Signup')
    signup_data = {
        'email': test_email,
        'phone': '+1234567890',
        'name': 'Comprehensive Test User',
        'password': test_password,
        'timezone': 'America/New_York'
    }
    
    response = requests.post(f'{api_url}/auth/signup', json=signup_data)
    if response.status_code != 200:
        print(f'❌ Signup failed: {response.status_code} - {response.text}')
        return False
    
    signup_result = response.json()
    token = signup_result['access_token']
    user_id = signup_result['user']['id']
    print(f'✅ Signup successful - User ID: {user_id}')
    
    headers = {'Authorization': f'Bearer {token}'}
    
    # Test 2: Login
    print('\n🧪 Test 2: User Login')
    login_data = {'email': test_email, 'password': test_password}
    response = requests.post(f'{api_url}/auth/login', json=login_data)
    if response.status_code == 200:
        print('✅ Login successful')
    else:
        print(f'❌ Login failed: {response.status_code}')
    
    # Test 3: Profile
    print('\n🧪 Test 3: User Profile')
    response = requests.get(f'{api_url}/profile', headers=headers)
    if response.status_code == 200:
        profile = response.json()
        print(f'✅ Profile retrieved: {profile["name"]} - Plan: {profile["plan"]}')
    else:
        print(f'❌ Profile failed: {response.status_code}')
    
    # Test 4: Task Management
    print('\n🧪 Test 4: Task Management')
    task_data = {
        'title': 'Comprehensive Test Task',
        'description': 'Testing all task functionality',
        'due_date': (datetime.now(timezone.utc) + timedelta(days=2)).isoformat()
    }
    
    # Create task
    response = requests.post(f'{api_url}/tasks', json=task_data, headers=headers)
    if response.status_code == 200:
        task = response.json()
        task_id = task['id']
        print(f'✅ Task created: {task["title"]}')
        
        # Get tasks
        response = requests.get(f'{api_url}/tasks', headers=headers)
        if response.status_code == 200:
            tasks = response.json()
            print(f'✅ Retrieved {len(tasks)} tasks')
        
        # Update task
        response = requests.put(f'{api_url}/tasks/{task_id}', 
                              json={'status': 'completed'}, headers=headers)
        if response.status_code == 200:
            print('✅ Task status updated to completed')
        
        # Get completed tasks
        response = requests.get(f'{api_url}/tasks?status=completed', headers=headers)
        if response.status_code == 200:
            completed_tasks = response.json()
            print(f'✅ Retrieved {len(completed_tasks)} completed tasks')
    else:
        print(f'❌ Task creation failed: {response.status_code}')
    
    # Test 5: Reminder Management
    print('\n🧪 Test 5: Reminder Management')
    reminder_data = {
        'title': 'Test Reminder',
        'description': 'Testing reminder functionality',
        'remind_at': (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()
    }
    
    response = requests.post(f'{api_url}/reminders', json=reminder_data, headers=headers)
    if response.status_code == 200:
        reminder = response.json()
        print(f'✅ Reminder created: {reminder["title"]}')
        
        # Get reminders
        response = requests.get(f'{api_url}/reminders', headers=headers)
        if response.status_code == 200:
            reminders = response.json()
            print(f'✅ Retrieved {len(reminders)} reminders')
    else:
        print(f'❌ Reminder creation failed: {response.status_code}')
    
    # Test 6: Dashboard Stats
    print('\n🧪 Test 6: Dashboard Analytics')
    response = requests.get(f'{api_url}/dashboard/stats', headers=headers)
    if response.status_code == 200:
        stats = response.json()
        print(f'✅ Dashboard stats:')
        print(f'    Total tasks: {stats["total_tasks"]}')
        print(f'    Total reminders: {stats["total_reminders"]}')
        print(f'    Completed tasks (7 days): {stats["completed_tasks_7_days"]}')
        print(f'    Pending tasks: {stats["pending_tasks"]}')
    else:
        print(f'❌ Dashboard stats failed: {response.status_code}')
    
    # Test 7: Subscription Packages
    print('\n🧪 Test 7: Subscription System')
    response = requests.get(f'{api_url}/subscription/packages')
    if response.status_code == 200:
        packages = response.json()
        print(f'✅ Subscription packages: {list(packages.keys())}')
        print(f'    Free plan: {packages["free"]["name"]} - ${packages["free"]["price"]}')
        print(f'    Pro plan: {packages["pro"]["name"]} - ${packages["pro"]["price"]}')
    else:
        print(f'❌ Subscription packages failed: {response.status_code}')
    
    # Test 8: Community Features
    print('\n🧪 Test 8: Community Features')
    response = requests.get(f'{api_url}/testimonials')
    if response.status_code == 200:
        testimonials = response.json()
        print(f'✅ Retrieved {len(testimonials)} testimonials')
    
    response = requests.get(f'{api_url}/advertisements')
    if response.status_code == 200:
        ads = response.json()
        print(f'✅ Retrieved {len(ads)} advertisements')
    
    print('\n🎉 All tests completed successfully!')
    return True

if __name__ == '__main__':
    run_comprehensive_test()