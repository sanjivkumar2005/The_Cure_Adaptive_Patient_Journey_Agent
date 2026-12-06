#!/usr/bin/env python3
"""Test patient registration"""
import requests
import json

backend_url = "http://localhost:8000"

# Same data as shown in your screenshot
patient_data = {
    "email": "sanjivkumar.aitech@gmail.com",
    "password": "test1234",
    "role": "patient",
    "full_name": "SANJIVKUMAR",
    "phone": "9080642927",
    "date_of_birth": "1990-01-01",
    "gender": "male"
}

print("Testing patient registration...")
print(f"Data: {json.dumps(patient_data, indent=2)}")

try:
    response = requests.post(
        f"{backend_url}/api/auth/register",
        json=patient_data,
        headers={"Content-Type": "application/json"}
    )
    
    print(f"\nStatus Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    
    if response.status_code == 201:
        print("\n✓ REGISTRATION SUCCESSFUL!")
    else:
        print("\n✗ REGISTRATION FAILED!")
        
except Exception as e:
    print(f"\n✗ Request failed: {e}")
