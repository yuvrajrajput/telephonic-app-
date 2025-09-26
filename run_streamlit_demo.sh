#!/bin/bash

echo "🚀 Starting Streamlit Hindi AI Demo"
echo "==================================="

# Check if streamlit is installed
if ! command -v streamlit &> /dev/null; then
    echo "📥 Installing Streamlit..."
    pip install streamlit
fi

# Check if servers are running
echo "🔍 Checking server status..."

if curl -s http://localhost:5000 > /dev/null; then
    echo "✅ Main app server running on port 5000"
else
    echo "❌ Main app server not running"
    echo "   Please start it: cd web_frontend && python3 app.py"
fi

if curl -s http://localhost:5002 > /dev/null; then
    echo "✅ Exotel webhook server running on port 5002"
else
    echo "❌ Exotel webhook server not running"
    echo "   Please start it: python3 exotel_webhooks.py"
fi

echo ""
echo "🌐 Starting Streamlit demo..."
echo "📱 The demo will be available at: http://localhost:8501"
echo "🌍 To share with others, use: streamlit run streamlit_hindi_ai.py --server.address 0.0.0.0"
echo ""

# Start Streamlit
streamlit run streamlit_hindi_ai.py --server.port 8501
