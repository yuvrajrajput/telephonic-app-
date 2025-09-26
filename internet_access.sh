#!/bin/bash

echo "🌐 Setting up Internet Access for Hindi AI Demo"
echo "==============================================="

# Check if servers are running
echo "🔍 Checking if servers are running..."

if curl -s http://localhost:5000 > /dev/null; then
    echo "✅ Main app server running on port 5000"
else
    echo "❌ Main app server not running"
    echo "   Please start it: cd web_frontend && python3 app.py"
    exit 1
fi

if curl -s http://localhost:5002 > /dev/null; then
    echo "✅ Exotel webhook server running on port 5002"
else
    echo "❌ Exotel webhook server not running"
    echo "   Please start it: python3 exotel_webhooks.py"
    exit 1
fi

echo ""
echo "🌍 Choose your internet access method:"
echo "1. ngrok (Recommended - Free, Easy)"
echo "2. Cloudflare Tunnel (Free, Secure)"
echo "3. LocalTunnel (Free, Simple)"
echo "4. Serveo (No installation)"
echo "5. Show all options"

read -p "Enter your choice (1-5): " choice

case $choice in
    1)
        echo "🚀 Setting up ngrok..."
        
        # Check if ngrok is installed
        if ! command -v ngrok &> /dev/null; then
            echo "📥 Installing ngrok..."
            tar -xzf ngrok-v3-stable-linux-amd64.tgz
            sudo mv ngrok /usr/local/bin/
            echo "✅ ngrok installed"
        fi
        
        echo ""
        echo "🔑 Next steps:"
        echo "1. Go to https://ngrok.com and sign up for free"
        echo "2. Get your auth token from dashboard"
        echo "3. Run: ngrok config add-authtoken YOUR_TOKEN"
        echo "4. Run: ngrok http 5000"
        echo "5. Share the https://xxx.ngrok.io URL"
        ;;
        
    2)
        echo "☁️ Setting up Cloudflare Tunnel..."
        
        if ! command -v cloudflared &> /dev/null; then
            echo "📥 Installing cloudflared..."
            wget https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64.deb
            sudo dpkg -i cloudflared-linux-amd64.deb
            echo "✅ cloudflared installed"
        fi
        
        echo "🚀 Starting Cloudflare tunnel..."
        echo "Share the URL that appears below:"
        cloudflared tunnel --url http://localhost:5000
        ;;
        
    3)
        echo "🔗 Setting up LocalTunnel..."
        
        if ! command -v lt &> /dev/null; then
            echo "📥 Installing LocalTunnel..."
            if ! command -v npm &> /dev/null; then
                echo "❌ Node.js/npm not installed. Please install Node.js first."
                exit 1
            fi
            npm install -g localtunnel
            echo "✅ LocalTunnel installed"
        fi
        
        echo "🚀 Starting LocalTunnel..."
        echo "Share the URL that appears below:"
        lt --port 5000
        ;;
        
    4)
        echo "🌐 Using Serveo (SSH tunnel)..."
        echo "🚀 Starting Serveo tunnel..."
        echo "Share the URL that appears below:"
        ssh -R 80:localhost:5000 serveo.net
        ;;
        
    5)
        echo ""
        echo "📋 All Internet Access Options:"
        echo "==============================="
        echo ""
        echo "1. 🌟 ngrok (Recommended)"
        echo "   - Free account required"
        echo "   - Easy setup"
        echo "   - Reliable"
        echo "   - URL: https://xxx.ngrok.io"
        echo ""
        echo "2. ☁️ Cloudflare Tunnel"
        echo "   - Free, no account needed"
        echo "   - Very secure"
        echo "   - URL: https://xxx.trycloudflare.com"
        echo ""
        echo "3. 🔗 LocalTunnel"
        echo "   - Free, no account needed"
        echo "   - Requires Node.js"
        echo "   - URL: https://xxx.loca.lt"
        echo ""
        echo "4. 🌐 Serveo"
        echo "   - Free, no installation"
        echo "   - Uses SSH"
        echo "   - URL: https://xxx.serveo.net"
        echo ""
        echo "5. ☁️ Cloud Deployment"
        echo "   - AWS EC2, DigitalOcean, etc."
        echo "   - Professional setup"
        echo "   - Custom domain possible"
        ;;
        
    *)
        echo "❌ Invalid choice"
        exit 1
        ;;
esac

echo ""
echo "🎉 Your Hindi AI demo will be accessible from anywhere!"
echo "📱 Share the URL with clients on any WiFi network"
