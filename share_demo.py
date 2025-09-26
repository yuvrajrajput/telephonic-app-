#!/usr/bin/env python3
"""
Hindi AI Demo Sharing Script
Helps you share your Vodafone Idea Hindi AI demo with clients
"""

import subprocess
import time
import webbrowser
import os
import sys

def print_banner():
    print("=" * 70)
    print("🎉 Vodafone Idea Hindi AI Demo Sharing")
    print("=" * 70)
    print()

def get_local_ip():
    """Get local IP address"""
    try:
        result = subprocess.run(['hostname', '-I'], capture_output=True, text=True)
        ip = result.stdout.strip().split()[0]
        return ip
    except:
        return "192.168.1.56"  # Fallback

def start_servers():
    """Start the required servers"""
    print("🚀 Starting Hindi AI servers...")
    
    # Check if servers are already running
    try:
        import requests
        response = requests.get("http://localhost:5000", timeout=2)
        print("✅ Main app server already running on port 5000")
    except:
        print("❌ Main app server not running")
        print("   Please start it manually: cd web_frontend && python3 app.py")
    
    try:
        response = requests.get("http://localhost:5002", timeout=2)
        print("✅ Exotel webhook server already running on port 5002")
    except:
        print("❌ Exotel webhook server not running")
        print("   Please start it manually: python3 exotel_webhooks.py")

def show_sharing_options():
    """Show different sharing options"""
    local_ip = get_local_ip()
    
    print("\n🌐 Demo Sharing Options:")
    print("-" * 50)
    
    print("\n1. 📱 Local Network (Same WiFi):")
    print(f"   Main App: http://{local_ip}:5000")
    print(f"   Webhooks: http://{local_ip}:5002")
    print("   ✅ Clients on same network can access")
    print("   ❌ Only works on same WiFi")
    
    print("\n2. 🌍 Internet Access (ngrok - Recommended):")
    print("   Step 1: Install ngrok")
    print("   Step 2: Run: ngrok http 5000")
    print("   Step 3: Share the https://xxx.ngrok.io URL")
    print("   ✅ Works from anywhere")
    print("   ✅ Free and easy")
    
    print("\n3. ☁️ Cloud Deployment:")
    print("   Deploy to AWS/DigitalOcean/Google Cloud")
    print("   ✅ Professional setup")
    print("   ✅ Custom domain")
    print("   ❌ Requires setup time")
    
    print("\n4. 📧 Demo Video:")
    print("   Record a screen demo")
    print("   Share video file")
    print("   ✅ No technical setup needed")
    print("   ❌ Not interactive")

def create_demo_instructions():
    """Create demo instructions for clients"""
    local_ip = get_local_ip()
    
    instructions = f"""
# 🎉 Vodafone Idea Hindi AI Demo Instructions

## 📱 How to Access the Demo:

### Option 1: Local Network Access
If you're on the same WiFi network:
- **Main Demo**: http://{local_ip}:5000
- **Admin Login**: Use admin credentials
- **Navigate to**: "Vodafone Idea Hindi AI Voice System" section

### Option 2: Internet Access (if ngrok is set up)
- **Demo URL**: [Will be provided separately]
- **Admin Login**: Use admin credentials
- **Navigate to**: "Vodafone Idea Hindi AI Voice System" section

## 🎯 What to Test:

### 1. System Testing
- Click "Test System" button
- Verify Hindi TTS and AI responses work
- Check system status indicators

### 2. Script Management
- Click "Edit Script" button
- View Vodafone Idea conversation script
- See all Hindi conversation flows

### 3. Make Test Calls
- Enter a test phone number
- Click "Start Vodafone Idea AI Call"
- Watch the call simulation
- View call history and results

### 4. Call Analysis
- View "Vodafone Idea AI Call History"
- Click "View" on any call
- See detailed conversation analysis
- Check lead qualification results

## 📞 Demo Features:

✅ **Professional Vodafone Idea Script**
✅ **Natural Hindi Voice (hi-IN)**
✅ **Complete Conversation Flow**
✅ **Lead Qualification**
✅ **Call Recording & Analysis**
✅ **Real-time Dashboard**
✅ **Admin Management**

## 🎬 Demo Script:

1. **Login as Admin**
2. **Navigate to Hindi AI Section**
3. **Test the System**
4. **Show Script Editor**
5. **Make a Test Call**
6. **View Call Results**
7. **Explain Lead Management**

## 📋 Key Points to Highlight:

- **India-focused**: Built for Indian businesses
- **Hindi Support**: Native Hindi voice and conversation
- **Vodafone Idea Script**: Professional sales conversation
- **Lead Management**: Automatic lead qualification
- **Call Recording**: Complete conversation tracking
- **Real-time Analytics**: Live dashboard updates

## 🚀 Production Ready:

The system is ready for production use with:
- Exotel integration for real calls
- Professional Hindi voice synthesis
- Complete conversation management
- Lead tracking and analytics
- Admin dashboard for management

---
*Demo prepared by: Your Company*
*Date: {time.strftime('%Y-%m-%d %H:%M:%S')}*
"""
    
    with open("demo_instructions.md", "w", encoding="utf-8") as f:
        f.write(instructions)
    
    print(f"\n📄 Demo instructions saved to: demo_instructions.md")

def main():
    print_banner()
    
    # Check servers
    start_servers()
    
    # Show sharing options
    show_sharing_options()
    
    # Create demo instructions
    create_demo_instructions()
    
    print("\n" + "=" * 70)
    print("🎯 Quick Start for Client Demo:")
    print("=" * 70)
    
    local_ip = get_local_ip()
    print(f"\n1. Share this URL with clients: http://{local_ip}:5000")
    print("2. Give them admin login credentials")
    print("3. Tell them to go to 'Vodafone Idea Hindi AI Voice System' section")
    print("4. They can test the system and make demo calls")
    
    print(f"\n📱 For internet access, use ngrok:")
    print("   ngrok http 5000")
    print("   Then share the https://xxx.ngrok.io URL")
    
    print(f"\n📄 Demo instructions saved to: demo_instructions.md")
    print("   Share this file with clients for detailed instructions")
    
    print("\n🎉 Your Hindi AI demo is ready to share!")

if __name__ == "__main__":
    main()
