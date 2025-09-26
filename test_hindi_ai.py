#!/usr/bin/env python3
"""
Test script for Hindi AI Voice System
"""

import requests
import json
import time

def test_hindi_ai_system():
    """Test the Hindi AI system through the web interface"""
    
    base_url = "http://localhost:5000"
    
    print("🤖 Testing Hindi AI Voice System...")
    print("=" * 50)
    
    # Test 1: Test Hindi AI system
    print("\n1. Testing Hindi AI System...")
    try:
        response = requests.get(f"{base_url}/api/hindi-ai/test")
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Status: {data.get('status', 'unknown')}")
            print(f"✅ TTS Working: {data.get('tts_working', False)}")
            print(f"✅ AI Response: {data.get('ai_response', 'No response')}")
        else:
            print(f"❌ Error: {response.status_code} - {response.text}")
    except Exception as e:
        print(f"❌ Connection Error: {e}")
    
    # Test 2: Get Hindi script
    print("\n2. Getting Hindi Script...")
    try:
        response = requests.get(f"{base_url}/api/hindi-ai/script")
        if response.status_code == 200:
            script = response.json()
            print("✅ Current Hindi Script:")
            for key, value in script.items():
                print(f"   {key}: {value[:50]}...")
        else:
            print(f"❌ Error: {response.status_code}")
    except Exception as e:
        print(f"❌ Connection Error: {e}")
    
    # Test 3: Make a test call
    print("\n3. Making Test Hindi AI Call...")
    try:
        call_data = {
            "name": "Test Customer",
            "phone": "+919876543210"
        }
        response = requests.post(
            f"{base_url}/api/hindi-ai/call",
            json=call_data,
            headers={'Content-Type': 'application/json'}
        )
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Call Status: {data.get('status', 'unknown')}")
            print(f"✅ Call ID: {data.get('call_sid', 'No ID')}")
            print(f"✅ Message: {data.get('message', 'No message')}")
        else:
            print(f"❌ Error: {response.status_code} - {response.text}")
    except Exception as e:
        print(f"❌ Connection Error: {e}")
    
    # Test 4: Get call history
    print("\n4. Getting Hindi AI Call History...")
    try:
        response = requests.get(f"{base_url}/api/hindi-ai/calls")
        if response.status_code == 200:
            calls = response.json()
            print(f"✅ Found {len(calls)} calls")
            for call in calls[:3]:  # Show first 3 calls
                print(f"   Call ID: {call.get('call_sid', 'No ID')[:8]}...")
                print(f"   Status: {call.get('step', 'Unknown')}")
                print(f"   Responses: {call.get('responses_count', 0)}")
        else:
            print(f"❌ Error: {response.status_code}")
    except Exception as e:
        print(f"❌ Connection Error: {e}")
    
    print("\n" + "=" * 50)
    print("🎉 Hindi AI Voice System Test Complete!")
    print("\nTo use the full system:")
    print("1. Go to http://localhost:5000")
    print("2. Login as admin")
    print("3. Scroll down to 'Hindi AI Voice System' section")
    print("4. Click 'Test System' to verify everything works")
    print("5. Click 'Edit Script' to customize Hindi conversation")
    print("6. Use 'Make Hindi AI Call' to test calling functionality")

if __name__ == "__main__":
    test_hindi_ai_system()
