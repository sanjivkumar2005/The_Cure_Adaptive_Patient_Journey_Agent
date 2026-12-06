#!/usr/bin/env python3
"""Quick test script to verify login functionality"""
import requests
import json

# Test credentials
credentials = {
    "email": "eastcoast@thecure.dev",
    "password": "EastCoast@2024"
}

# Backend URL
backend_url = "http://localhost:8000"

print("=" * 60)
print("Testing THE CURE Login")
print("=" * 60)

# Test 1: Check if backend is responding
print("\n1. Testing backend health...")
try:
    response = requests.get(f"{backend_url}/health")
    if response.status_code == 200:
        print(f"   ✓ Backend is responding: {response.json()}")
    else:
        print(f"   ✗ Backend health check failed: {response.status_code}")
except Exception as e:
    print(f"   ✗ Backend connection failed: {e}")
    exit(1)

# Test 2: Try login
print("\n2. Testing login with credentials:")
print(f"   Email: {credentials['email']}")
print(f"   Password: {credentials['password']}")

try:
    response = requests.post(
        f"{backend_url}/api/auth/login",
        json=credentials,
        headers={"Content-Type": "application/json"}
    )
    
    print(f"   Status Code: {response.status_code}")
    print(f"   Response: {json.dumps(response.json(), indent=2)}")
    
    if response.status_code == 200:
        print("\n✓ LOGIN SUCCESSFUL!")
        data = response.json()
        print(f"   Access Token: {data.get('access_token', 'N/A')[:50]}...")
        print(f"   User Role: {data.get('user', {}).get('role', 'N/A')}")
    else:
        print("\n✗ LOGIN FAILED!")
        
except Exception as e:
    print(f"   ✗ Login request failed: {e}")

print("\n" + "=" * 60)
