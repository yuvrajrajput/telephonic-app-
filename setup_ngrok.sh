#!/bin/bash

echo "🌐 Setting up ngrok for Hindi AI Demo Sharing"
echo "=============================================="

# Check if ngrok is already installed
if command -v ngrok &> /dev/null; then
    echo "✅ ngrok is already installed"
else
    echo "📥 Installing ngrok..."
    
    # Download and install ngrok
    wget https://bin.equinox.io/c/bNyj1mQVY4c/ngrok-v3-stable-linux-amd64.tgz
    tar -xzf ngrok-v3-stable-linux-amd64.tgz
    sudo mv ngrok /usr/local/bin/
    rm ngrok-v3-stable-linux-amd64.tgz
    
    echo "✅ ngrok installed successfully"
fi

echo ""
echo "🔑 Next Steps:"
echo "1. Go to https://ngrok.com and sign up for free"
echo "2. Get your auth token from the dashboard"
echo "3. Run: ngrok config add-authtoken YOUR_TOKEN"
echo "4. Run: ngrok http 5000"
echo "5. Share the https://xxx.ngrok.io URL with clients"
echo ""
echo "🎉 Your Hindi AI demo will be accessible from anywhere!"

# Create a simple start script
cat > start_demo.sh << 'EOF'
#!/bin/bash
echo "🚀 Starting Hindi AI Demo with ngrok..."
echo "========================================"

# Check if servers are running
if ! curl -s http://localhost:5000 > /dev/null; then
    echo "❌ Main app server not running on port 5000"
    echo "   Please start it first: cd web_frontend && python3 app.py"
    exit 1
fi

if ! curl -s http://localhost:5002 > /dev/null; then
    echo "❌ Exotel webhook server not running on port 5002"
    echo "   Please start it first: python3 exotel_webhooks.py"
    exit 1
fi

echo "✅ Servers are running"
echo "🌐 Starting ngrok tunnel..."
echo ""
echo "📱 Share the https://xxx.ngrok.io URL with your clients"
echo "🎯 They can access the Hindi AI demo from anywhere!"
echo ""

ngrok http 5000
EOF

chmod +x start_demo.sh

echo "📄 Created start_demo.sh script"
echo "   Run: ./start_demo.sh to start the demo with ngrok"
