#!/bin/bash

echo "🚀 GitHub Deployment Script for Vodafone Idea Hindi AI System"
echo "=============================================================="
echo ""

# Check if git is initialized
if [ ! -d ".git" ]; then
    echo "❌ Git not initialized. Please run: git init"
    exit 1
fi

echo "📋 Step 1: Create GitHub Repository"
echo "-----------------------------------"
echo "1. Go to https://github.com"
echo "2. Click '+' → 'New repository'"
echo "3. Name: Telephonic_App"
echo "4. Make it PUBLIC ✅"
echo "5. Don't add README, .gitignore, or license"
echo "6. Click 'Create repository'"
echo ""

read -p "Press Enter when you've created the repository..."

echo ""
echo "📋 Step 2: Enter Your GitHub Repository URL"
echo "-------------------------------------------"
echo "After creating the repository, GitHub will show you a URL like:"
echo "https://github.com/YOUR_USERNAME/Telephonic_App.git"
echo ""

read -p "Enter your GitHub repository URL: " REPO_URL

if [ -z "$REPO_URL" ]; then
    echo "❌ No URL provided. Exiting."
    exit 1
fi

echo ""
echo "🚀 Step 3: Deploying to GitHub..."
echo "--------------------------------"

# Add remote origin
echo "Adding remote origin..."
git remote add origin $REPO_URL

# Rename branch to main
echo "Renaming branch to main..."
git branch -M main

# Push to GitHub
echo "Pushing code to GitHub..."
git push -u origin main

echo ""
echo "✅ Step 4: Enable GitHub Pages"
echo "------------------------------"
echo "1. Go to your repository on GitHub"
echo "2. Click 'Settings' tab"
echo "3. Scroll down to 'Pages' in left sidebar"
echo "4. Source: 'Deploy from a branch'"
echo "5. Branch: 'main'"
echo "6. Folder: '/ (root)'"
echo "7. Click 'Save'"
echo ""

echo "🎉 Your demo will be live at:"
echo "https://$(echo $REPO_URL | sed 's/.*github.com\///' | sed 's/\.git$//' | sed 's/\/.*$//').github.io/$(echo $REPO_URL | sed 's/.*\///' | sed 's/\.git$//')/"
echo ""

echo "📱 Demo URLs for Clients:"
echo "• GitHub Pages: https://$(echo $REPO_URL | sed 's/.*github.com\///' | sed 's/\.git$//' | sed 's/\/.*$//').github.io/$(echo $REPO_URL | sed 's/.*\///' | sed 's/\.git$//')/"
echo "• Local Admin: http://localhost:5000 (admin/admin123)"
echo "• Local Agent: http://localhost:5000 (agent/agent123)"
echo "• Mobile Demo: http://192.168.1.56:8503"
echo ""

echo "🎯 Your Vodafone Idea Hindi AI System is now live on GitHub Pages!"
echo "Share the GitHub Pages URL with your clients for a professional demo."

