#!/usr/bin/env python3
"""
EventHub Backend API Testing Suite
Tests all backend endpoints comprehensively
"""

import requests
import json
import os
from datetime import datetime, timedelta
import base64

# Get backend URL from frontend .env file
def get_backend_url():
    try:
        with open('/app/frontend/.env', 'r') as f:
            for line in f:
                if line.startswith('EXPO_PUBLIC_BACKEND_URL='):
                    return line.split('=', 1)[1].strip()
    except:
        pass
    return "http://localhost:8001"

BASE_URL = get_backend_url() + "/api"
print(f"Testing backend at: {BASE_URL}")

# Test data
TEST_USER_1 = {
    "email": "alice.johnson@eventhub.com",
    "password": "SecurePass123!",
    "name": "Alice Johnson"
}

TEST_USER_2 = {
    "email": "bob.smith@eventhub.com", 
    "password": "MyPassword456!",
    "name": "Bob Smith"
}

TEST_EVENT_1 = {
    "title": "Tech Conference 2025",
    "description": "Annual technology conference featuring latest innovations in AI, blockchain, and cloud computing. Join industry leaders for networking and learning.",
    "category": "Technical",
    "date": "2025-03-15",
    "time": "09:00",
    "location": "Convention Center, Downtown",
    "image": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==",
    "registration_limit": 100
}

TEST_EVENT_2 = {
    "title": "Cultural Festival",
    "description": "Celebrate diversity with music, dance, food, and art from around the world. Family-friendly event with activities for all ages.",
    "category": "Cultural", 
    "date": "2025-04-20",
    "time": "14:00",
    "location": "City Park Amphitheater",
    "registration_limit": 200
}

TEST_EVENT_3 = {
    "title": "Professional Networking Mixer",
    "description": "Connect with professionals from various industries. Great opportunity for career growth and business partnerships.",
    "category": "Professional",
    "date": "2025-02-28",
    "time": "18:30", 
    "location": "Business District Hotel"
}

# Global variables to store test data
auth_token_1 = None
auth_token_2 = None
user_1_id = None
user_2_id = None
event_1_id = None
event_2_id = None
event_3_id = None

def print_test_result(test_name, success, details=""):
    status = "✅ PASS" if success else "❌ FAIL"
    print(f"{status} {test_name}")
    if details:
        print(f"    {details}")
    if not success:
        print()

def test_auth_register():
    """Test user registration endpoint"""
    global auth_token_1, user_1_id, auth_token_2, user_2_id
    
    print("\n=== Testing Authentication - Register ===")
    
    # Test User 1 Registration
    try:
        response = requests.post(f"{BASE_URL}/auth/register", json=TEST_USER_1)
        
        if response.status_code == 200:
            data = response.json()
            if "token" in data and "user" in data:
                auth_token_1 = data["token"]
                user_1_id = data["user"]["id"]
                print_test_result("User 1 Registration", True, f"User ID: {user_1_id}")
            else:
                print_test_result("User 1 Registration", False, "Missing token or user in response")
                return False
        else:
            print_test_result("User 1 Registration", False, f"Status: {response.status_code}, Response: {response.text}")
            return False
            
    except Exception as e:
        print_test_result("User 1 Registration", False, f"Exception: {str(e)}")
        return False
    
    # Test User 2 Registration
    try:
        response = requests.post(f"{BASE_URL}/auth/register", json=TEST_USER_2)
        
        if response.status_code == 200:
            data = response.json()
            if "token" in data and "user" in data:
                auth_token_2 = data["token"]
                user_2_id = data["user"]["id"]
                print_test_result("User 2 Registration", True, f"User ID: {user_2_id}")
            else:
                print_test_result("User 2 Registration", False, "Missing token or user in response")
                return False
        else:
            print_test_result("User 2 Registration", False, f"Status: {response.status_code}, Response: {response.text}")
            return False
            
    except Exception as e:
        print_test_result("User 2 Registration", False, f"Exception: {str(e)}")
        return False
    
    # Test duplicate registration (should fail)
    try:
        response = requests.post(f"{BASE_URL}/auth/register", json=TEST_USER_1)
        if response.status_code == 400:
            print_test_result("Duplicate Registration Prevention", True, "Correctly rejected duplicate email")
        else:
            print_test_result("Duplicate Registration Prevention", False, f"Should have returned 400, got {response.status_code}")
    except Exception as e:
        print_test_result("Duplicate Registration Prevention", False, f"Exception: {str(e)}")
        
    return True

def test_auth_login():
    """Test user login endpoint"""
    global auth_token_1, auth_token_2
    
    print("\n=== Testing Authentication - Login ===")
    
    # Test valid login
    try:
        response = requests.post(f"{BASE_URL}/auth/login", json={
            "email": TEST_USER_1["email"],
            "password": TEST_USER_1["password"]
        })
        
        if response.status_code == 200:
            data = response.json()
            if "token" in data and "user" in data:
                auth_token_1 = data["token"]  # Update token
                print_test_result("Valid Login", True, f"Token received for {data['user']['name']}")
            else:
                print_test_result("Valid Login", False, "Missing token or user in response")
                return False
        else:
            print_test_result("Valid Login", False, f"Status: {response.status_code}, Response: {response.text}")
            return False
            
    except Exception as e:
        print_test_result("Valid Login", False, f"Exception: {str(e)}")
        return False
    
    # Test invalid credentials
    try:
        response = requests.post(f"{BASE_URL}/auth/login", json={
            "email": TEST_USER_1["email"],
            "password": "wrongpassword"
        })
        
        if response.status_code == 401:
            print_test_result("Invalid Credentials Rejection", True, "Correctly rejected wrong password")
        else:
            print_test_result("Invalid Credentials Rejection", False, f"Should have returned 401, got {response.status_code}")
    except Exception as e:
        print_test_result("Invalid Credentials Rejection", False, f"Exception: {str(e)}")
        
    return True

def test_auth_me():
    """Test get current user profile endpoint"""
    print("\n=== Testing Authentication - Get Profile ===")
    
    if not auth_token_1:
        print_test_result("Get Profile", False, "No auth token available")
        return False
    
    try:
        headers = {"Authorization": f"Bearer {auth_token_1}"}
        response = requests.get(f"{BASE_URL}/auth/me", headers=headers)
        
        if response.status_code == 200:
            data = response.json()
            if "id" in data and "email" in data and "name" in data:
                print_test_result("Get Profile", True, f"Profile: {data['name']} ({data['email']})")
            else:
                print_test_result("Get Profile", False, "Missing required fields in response")
                return False
        else:
            print_test_result("Get Profile", False, f"Status: {response.status_code}, Response: {response.text}")
            return False
            
    except Exception as e:
        print_test_result("Get Profile", False, f"Exception: {str(e)}")
        return False
    
    # Test without auth token
    try:
        response = requests.get(f"{BASE_URL}/auth/me")
        if response.status_code == 403:
            print_test_result("Unauthorized Access Prevention", True, "Correctly rejected request without token")
        else:
            print_test_result("Unauthorized Access Prevention", False, f"Should have returned 403, got {response.status_code}")
    except Exception as e:
        print_test_result("Unauthorized Access Prevention", False, f"Exception: {str(e)}")
        
    return True

def test_create_events():
    """Test event creation endpoint"""
    global event_1_id, event_2_id, event_3_id
    
    print("\n=== Testing Event Management - Create Events ===")
    
    if not auth_token_1:
        print_test_result("Create Events", False, "No auth token available")
        return False
    
    headers = {"Authorization": f"Bearer {auth_token_1}"}
    
    # Create Event 1
    try:
        response = requests.post(f"{BASE_URL}/events", json=TEST_EVENT_1, headers=headers)
        
        if response.status_code == 200:
            data = response.json()
            if "id" in data:
                event_1_id = data["id"]
                print_test_result("Create Event 1", True, f"Event ID: {event_1_id}")
            else:
                print_test_result("Create Event 1", False, "Missing event ID in response")
                return False
        else:
            print_test_result("Create Event 1", False, f"Status: {response.status_code}, Response: {response.text}")
            return False
            
    except Exception as e:
        print_test_result("Create Event 1", False, f"Exception: {str(e)}")
        return False
    
    # Create Event 2 with User 2
    headers_2 = {"Authorization": f"Bearer {auth_token_2}"}
    try:
        response = requests.post(f"{BASE_URL}/events", json=TEST_EVENT_2, headers=headers_2)
        
        if response.status_code == 200:
            data = response.json()
            if "id" in data:
                event_2_id = data["id"]
                print_test_result("Create Event 2", True, f"Event ID: {event_2_id}")
            else:
                print_test_result("Create Event 2", False, "Missing event ID in response")
                return False
        else:
            print_test_result("Create Event 2", False, f"Status: {response.status_code}, Response: {response.text}")
            return False
            
    except Exception as e:
        print_test_result("Create Event 2", False, f"Exception: {str(e)}")
        return False
    
    # Create Event 3 with User 1
    try:
        response = requests.post(f"{BASE_URL}/events", json=TEST_EVENT_3, headers=headers)
        
        if response.status_code == 200:
            data = response.json()
            if "id" in data:
                event_3_id = data["id"]
                print_test_result("Create Event 3", True, f"Event ID: {event_3_id}")
            else:
                print_test_result("Create Event 3", False, "Missing event ID in response")
                return False
        else:
            print_test_result("Create Event 3", False, f"Status: {response.status_code}, Response: {response.text}")
            return False
            
    except Exception as e:
        print_test_result("Create Event 3", False, f"Exception: {str(e)}")
        return False
    
    return True

def test_list_events():
    """Test event listing endpoint"""
    print("\n=== Testing Event Management - List Events ===")
    
    if not auth_token_1:
        print_test_result("List Events", False, "No auth token available")
        return False
    
    headers = {"Authorization": f"Bearer {auth_token_1}"}
    
    # Test list all events
    try:
        response = requests.get(f"{BASE_URL}/events", headers=headers)
        
        if response.status_code == 200:
            data = response.json()
            if isinstance(data, list) and len(data) >= 3:
                print_test_result("List All Events", True, f"Found {len(data)} events")
                
                # Verify event structure
                event = data[0]
                required_fields = ["id", "title", "description", "category", "date", "time", "location", "organizer_name", "registered_count"]
                if all(field in event for field in required_fields):
                    print_test_result("Event Structure Validation", True, "All required fields present")
                else:
                    missing = [field for field in required_fields if field not in event]
                    print_test_result("Event Structure Validation", False, f"Missing fields: {missing}")
            else:
                print_test_result("List All Events", False, f"Expected at least 3 events, got {len(data) if isinstance(data, list) else 'non-list'}")
                return False
        else:
            print_test_result("List All Events", False, f"Status: {response.status_code}, Response: {response.text}")
            return False
            
    except Exception as e:
        print_test_result("List All Events", False, f"Exception: {str(e)}")
        return False
    
    # Test category filtering
    try:
        response = requests.get(f"{BASE_URL}/events?category=Technical", headers=headers)
        
        if response.status_code == 200:
            data = response.json()
            if isinstance(data, list):
                technical_events = [e for e in data if e["category"] == "Technical"]
                if len(technical_events) >= 1:
                    print_test_result("Category Filtering", True, f"Found {len(technical_events)} Technical events")
                else:
                    print_test_result("Category Filtering", False, "No Technical events found")
            else:
                print_test_result("Category Filtering", False, "Response is not a list")
        else:
            print_test_result("Category Filtering", False, f"Status: {response.status_code}")
            
    except Exception as e:
        print_test_result("Category Filtering", False, f"Exception: {str(e)}")
    
    # Test search functionality
    try:
        response = requests.get(f"{BASE_URL}/events?search=Tech", headers=headers)
        
        if response.status_code == 200:
            data = response.json()
            if isinstance(data, list) and len(data) >= 1:
                print_test_result("Search Functionality", True, f"Found {len(data)} events matching 'Tech'")
            else:
                print_test_result("Search Functionality", False, "No events found for search term 'Tech'")
        else:
            print_test_result("Search Functionality", False, f"Status: {response.status_code}")
            
    except Exception as e:
        print_test_result("Search Functionality", False, f"Exception: {str(e)}")
        
    return True

def test_get_single_event():
    """Test get single event endpoint"""
    print("\n=== Testing Event Management - Get Single Event ===")
    
    if not auth_token_1 or not event_1_id:
        print_test_result("Get Single Event", False, "No auth token or event ID available")
        return False
    
    headers = {"Authorization": f"Bearer {auth_token_1}"}
    
    try:
        response = requests.get(f"{BASE_URL}/events/{event_1_id}", headers=headers)
        
        if response.status_code == 200:
            data = response.json()
            required_fields = ["id", "title", "description", "category", "date", "time", "location", "organizer_name", "registered_count", "is_registered"]
            if all(field in data for field in required_fields):
                print_test_result("Get Single Event", True, f"Event: {data['title']}")
            else:
                missing = [field for field in required_fields if field not in data]
                print_test_result("Get Single Event", False, f"Missing fields: {missing}")
                return False
        else:
            print_test_result("Get Single Event", False, f"Status: {response.status_code}, Response: {response.text}")
            return False
            
    except Exception as e:
        print_test_result("Get Single Event", False, f"Exception: {str(e)}")
        return False
    
    # Test invalid event ID
    try:
        response = requests.get(f"{BASE_URL}/events/invalid_id", headers=headers)
        if response.status_code == 404:
            print_test_result("Invalid Event ID Handling", True, "Correctly returned 404 for invalid ID")
        else:
            print_test_result("Invalid Event ID Handling", False, f"Should have returned 404, got {response.status_code}")
    except Exception as e:
        print_test_result("Invalid Event ID Handling", False, f"Exception: {str(e)}")
        
    return True

def test_event_registration():
    """Test event registration endpoints"""
    print("\n=== Testing Event Registration ===")
    
    if not auth_token_1 or not event_2_id:
        print_test_result("Event Registration", False, "No auth token or event ID available")
        return False
    
    headers = {"Authorization": f"Bearer {auth_token_1}"}
    
    # Register for event
    try:
        response = requests.post(f"{BASE_URL}/events/{event_2_id}/register", headers=headers)
        
        if response.status_code == 200:
            data = response.json()
            if "message" in data and "event_id" in data:
                print_test_result("Register for Event", True, f"Registered for event {event_2_id}")
            else:
                print_test_result("Register for Event", False, "Missing required fields in response")
                return False
        else:
            print_test_result("Register for Event", False, f"Status: {response.status_code}, Response: {response.text}")
            return False
            
    except Exception as e:
        print_test_result("Register for Event", False, f"Exception: {str(e)}")
        return False
    
    # Test duplicate registration (should fail)
    try:
        response = requests.post(f"{BASE_URL}/events/{event_2_id}/register", headers=headers)
        if response.status_code == 400:
            print_test_result("Duplicate Registration Prevention", True, "Correctly rejected duplicate registration")
        else:
            print_test_result("Duplicate Registration Prevention", False, f"Should have returned 400, got {response.status_code}")
    except Exception as e:
        print_test_result("Duplicate Registration Prevention", False, f"Exception: {str(e)}")
    
    # Register User 2 for Event 1 (to test registration limits later)
    headers_2 = {"Authorization": f"Bearer {auth_token_2}"}
    try:
        response = requests.post(f"{BASE_URL}/events/{event_1_id}/register", headers=headers_2)
        if response.status_code == 200:
            print_test_result("User 2 Register for Event 1", True, "Successfully registered")
        else:
            print_test_result("User 2 Register for Event 1", False, f"Status: {response.status_code}")
    except Exception as e:
        print_test_result("User 2 Register for Event 1", False, f"Exception: {str(e)}")
        
    return True

def test_my_events():
    """Test get user's registered events endpoint"""
    print("\n=== Testing User Events - My Registered Events ===")
    
    if not auth_token_1:
        print_test_result("My Events", False, "No auth token available")
        return False
    
    headers = {"Authorization": f"Bearer {auth_token_1}"}
    
    try:
        response = requests.get(f"{BASE_URL}/my-events", headers=headers)
        
        if response.status_code == 200:
            data = response.json()
            if "upcoming" in data and "past" in data:
                upcoming_count = len(data["upcoming"])
                past_count = len(data["past"])
                print_test_result("My Events", True, f"Upcoming: {upcoming_count}, Past: {past_count}")
                
                # Verify structure if events exist
                if upcoming_count > 0:
                    event = data["upcoming"][0]
                    required_fields = ["id", "title", "category", "date", "time", "location", "is_registered"]
                    if all(field in event for field in required_fields):
                        print_test_result("My Events Structure", True, "All required fields present")
                    else:
                        missing = [field for field in required_fields if field not in event]
                        print_test_result("My Events Structure", False, f"Missing fields: {missing}")
            else:
                print_test_result("My Events", False, "Missing 'upcoming' or 'past' in response")
                return False
        else:
            print_test_result("My Events", False, f"Status: {response.status_code}, Response: {response.text}")
            return False
            
    except Exception as e:
        print_test_result("My Events", False, f"Exception: {str(e)}")
        return False
        
    return True

def test_my_organized_events():
    """Test get user's organized events endpoint"""
    print("\n=== Testing User Events - My Organized Events ===")
    
    if not auth_token_1:
        print_test_result("My Organized Events", False, "No auth token available")
        return False
    
    headers = {"Authorization": f"Bearer {auth_token_1}"}
    
    try:
        response = requests.get(f"{BASE_URL}/my-organized-events", headers=headers)
        
        if response.status_code == 200:
            data = response.json()
            if isinstance(data, list):
                print_test_result("My Organized Events", True, f"Found {len(data)} organized events")
                
                # Verify structure if events exist
                if len(data) > 0:
                    event = data[0]
                    required_fields = ["id", "title", "category", "date", "time", "location", "registered_count"]
                    if all(field in event for field in required_fields):
                        print_test_result("Organized Events Structure", True, "All required fields present")
                    else:
                        missing = [field for field in required_fields if field not in event]
                        print_test_result("Organized Events Structure", False, f"Missing fields: {missing}")
            else:
                print_test_result("My Organized Events", False, "Response is not a list")
                return False
        else:
            print_test_result("My Organized Events", False, f"Status: {response.status_code}, Response: {response.text}")
            return False
            
    except Exception as e:
        print_test_result("My Organized Events", False, f"Exception: {str(e)}")
        return False
        
    return True

def test_update_event():
    """Test event update endpoint"""
    print("\n=== Testing Event Management - Update Event ===")
    
    if not auth_token_1 or not event_1_id:
        print_test_result("Update Event", False, "No auth token or event ID available")
        return False
    
    headers = {"Authorization": f"Bearer {auth_token_1}"}
    
    # Update event (User 1 updating their own event)
    update_data = {
        "title": "Updated Tech Conference 2025",
        "description": "Updated description with more details about the conference agenda and speakers.",
        "registration_limit": 150
    }
    
    try:
        response = requests.put(f"{BASE_URL}/events/{event_1_id}", json=update_data, headers=headers)
        
        if response.status_code == 200:
            data = response.json()
            if "message" in data:
                print_test_result("Update Own Event", True, "Successfully updated event")
            else:
                print_test_result("Update Own Event", False, "Missing message in response")
                return False
        else:
            print_test_result("Update Own Event", False, f"Status: {response.status_code}, Response: {response.text}")
            return False
            
    except Exception as e:
        print_test_result("Update Own Event", False, f"Exception: {str(e)}")
        return False
    
    # Test unauthorized update (User 1 trying to update User 2's event)
    try:
        response = requests.put(f"{BASE_URL}/events/{event_2_id}", json=update_data, headers=headers)
        if response.status_code == 403:
            print_test_result("Unauthorized Update Prevention", True, "Correctly rejected unauthorized update")
        else:
            print_test_result("Unauthorized Update Prevention", False, f"Should have returned 403, got {response.status_code}")
    except Exception as e:
        print_test_result("Unauthorized Update Prevention", False, f"Exception: {str(e)}")
        
    return True

def test_unregister_from_event():
    """Test event unregistration endpoint"""
    print("\n=== Testing Event Registration - Unregister ===")
    
    if not auth_token_1 or not event_2_id:
        print_test_result("Unregister from Event", False, "No auth token or event ID available")
        return False
    
    headers = {"Authorization": f"Bearer {auth_token_1}"}
    
    try:
        response = requests.delete(f"{BASE_URL}/events/{event_2_id}/register", headers=headers)
        
        if response.status_code == 200:
            data = response.json()
            if "message" in data:
                print_test_result("Unregister from Event", True, "Successfully unregistered")
            else:
                print_test_result("Unregister from Event", False, "Missing message in response")
                return False
        else:
            print_test_result("Unregister from Event", False, f"Status: {response.status_code}, Response: {response.text}")
            return False
            
    except Exception as e:
        print_test_result("Unregister from Event", False, f"Exception: {str(e)}")
        return False
    
    # Test unregistering from event not registered for
    try:
        response = requests.delete(f"{BASE_URL}/events/{event_2_id}/register", headers=headers)
        if response.status_code == 404:
            print_test_result("Unregister Non-registered Event", True, "Correctly returned 404 for non-registered event")
        else:
            print_test_result("Unregister Non-registered Event", False, f"Should have returned 404, got {response.status_code}")
    except Exception as e:
        print_test_result("Unregister Non-registered Event", False, f"Exception: {str(e)}")
        
    return True

def test_delete_event():
    """Test event deletion endpoint"""
    print("\n=== Testing Event Management - Delete Event ===")
    
    if not auth_token_1 or not event_3_id:
        print_test_result("Delete Event", False, "No auth token or event ID available")
        return False
    
    headers = {"Authorization": f"Bearer {auth_token_1}"}
    
    # Delete own event
    try:
        response = requests.delete(f"{BASE_URL}/events/{event_3_id}", headers=headers)
        
        if response.status_code == 200:
            data = response.json()
            if "message" in data:
                print_test_result("Delete Own Event", True, "Successfully deleted event")
            else:
                print_test_result("Delete Own Event", False, "Missing message in response")
                return False
        else:
            print_test_result("Delete Own Event", False, f"Status: {response.status_code}, Response: {response.text}")
            return False
            
    except Exception as e:
        print_test_result("Delete Own Event", False, f"Exception: {str(e)}")
        return False
    
    # Test unauthorized deletion (User 1 trying to delete User 2's event)
    try:
        response = requests.delete(f"{BASE_URL}/events/{event_2_id}", headers=headers)
        if response.status_code == 403:
            print_test_result("Unauthorized Delete Prevention", True, "Correctly rejected unauthorized deletion")
        else:
            print_test_result("Unauthorized Delete Prevention", False, f"Should have returned 403, got {response.status_code}")
    except Exception as e:
        print_test_result("Unauthorized Delete Prevention", False, f"Exception: {str(e)}")
        
    return True

def run_all_tests():
    """Run all backend tests in sequence"""
    print("🚀 Starting EventHub Backend API Tests")
    print("=" * 50)
    
    test_results = []
    
    # Authentication Tests
    test_results.append(("User Registration", test_auth_register()))
    test_results.append(("User Login", test_auth_login()))
    test_results.append(("Get User Profile", test_auth_me()))
    
    # Event Management Tests
    test_results.append(("Create Events", test_create_events()))
    test_results.append(("List Events", test_list_events()))
    test_results.append(("Get Single Event", test_get_single_event()))
    test_results.append(("Update Event", test_update_event()))
    
    # Event Registration Tests
    test_results.append(("Event Registration", test_event_registration()))
    test_results.append(("Unregister from Event", test_unregister_from_event()))
    
    # User Events Tests
    test_results.append(("My Registered Events", test_my_events()))
    test_results.append(("My Organized Events", test_my_organized_events()))
    
    # Cleanup Tests
    test_results.append(("Delete Event", test_delete_event()))
    
    # Summary
    print("\n" + "=" * 50)
    print("🏁 TEST SUMMARY")
    print("=" * 50)
    
    passed = 0
    failed = 0
    
    for test_name, result in test_results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} {test_name}")
        if result:
            passed += 1
        else:
            failed += 1
    
    print(f"\nTotal Tests: {len(test_results)}")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print(f"Success Rate: {(passed/len(test_results)*100):.1f}%")
    
    if failed == 0:
        print("\n🎉 All tests passed! Backend APIs are working correctly.")
    else:
        print(f"\n⚠️  {failed} test(s) failed. Please check the issues above.")
    
    return failed == 0

if __name__ == "__main__":
    success = run_all_tests()
    exit(0 if success else 1)