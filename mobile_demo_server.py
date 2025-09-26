#!/usr/bin/env python3
"""
Mobile Demo Server for Vodafone Idea Hindi AI System
Serves a mobile-friendly demo page
"""

from flask import Flask, send_file, request, jsonify
import os
import webbrowser
import threading
import time

app = Flask(__name__)

@app.route('/')
def mobile_demo():
    """Serve the mobile-friendly demo page"""
    return send_file('mobile_demo.html')

@app.route('/api/status')
def api_status():
    """API status endpoint"""
    return jsonify({
        'status': 'success',
        'message': 'Mobile demo server is running',
        'features': [
            'Mobile-friendly interface',
            'Hindi AI voice system',
            'Vodafone Idea script',
            'Call simulation',
            'Real-time analytics'
        ]
    })

def open_browser():
    """Open browser after a short delay"""
    time.sleep(2)
    webbrowser.open('http://localhost:8503')

if __name__ == '__main__':
    print("🚀 Starting Mobile Demo Server...")
    print("=" * 50)
    print("📱 Mobile-friendly Vodafone Idea Hindi AI Demo")
    print("🌐 URL: http://localhost:8503")
    print("📱 Mobile URL: http://192.168.1.56:8503")
    print("=" * 50)
    print()
    print("✅ Features:")
    print("  • Mobile-optimized interface")
    print("  • Hindi AI voice system testing")
    print("  • Vodafone Idea script display")
    print("  • Call simulation and analytics")
    print("  • Works on all mobile devices")
    print()
    print("🔗 Share these URLs with clients:")
    print("  • Local: http://192.168.1.56:8503")
    print("  • Internet: Use ngrok for global access")
    print()
    
    # Open browser in a separate thread
    browser_thread = threading.Thread(target=open_browser)
    browser_thread.daemon = True
    browser_thread.start()
    
    # Start the server
    app.run(host='0.0.0.0', port=8503, debug=False)
