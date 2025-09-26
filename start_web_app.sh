#!/bin/bash

echo "=========================================="
echo "Telephonic App - Web Frontend"
echo "=========================================="
echo ""
echo "🚀 Starting Web Application..."
echo ""

# Check if Flask is installed
if ! python3 -c "import flask" 2>/dev/null; then
    echo "Installing Flask..."
    pip3 install flask
fi

# Start the web application
echo "📱 Web Application is starting..."
echo ""
echo "🌐 Access the application at:"
echo "   http://localhost:5000"
echo "   http://127.0.0.1:5000"
echo ""
echo "👥 Login Credentials:"
echo "   Admin:  admin / admin123"
echo "   Agent:  agent / agent123"
echo ""
echo "📋 Features:"
echo "   ✅ Modern web interface"
echo "   ✅ Role-based access (Admin/Agent)"
echo "   ✅ Contact management"
echo "   ✅ DND checking"
echo "   ✅ Call management"
echo "   ✅ Real-time dashboard"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

cd web_frontend
python3 app.py


