#!/bin/bash

# Setup and run script for Telephonic App

echo "=========================================="
echo "Telephonic App - Setup and Run Script"
echo "=========================================="

# Check if running as root
if [ "$EUID" -eq 0 ]; then
    echo "Please don't run this script as root. Run as regular user."
    exit 1
fi

# Function to install system dependencies
install_dependencies() {
    echo "Installing system dependencies..."
    
    # Update package list
    sudo apt update
    
    # Install tkinter
    echo "Installing python3-tk..."
    sudo apt install -y python3-tk
    
    # Install portaudio for PyAudio
    echo "Installing portaudio development libraries..."
    sudo apt install -y portaudio19-dev python3-dev build-essential
    
    echo "System dependencies installed successfully!"
}

# Function to install Python packages
install_python_packages() {
    echo "Installing Python packages..."
    
    # Install PyAudio separately (it might fail in requirements.txt)
    pip3 install pyaudio
    
    # Install other requirements
    pip3 install -r requirements.txt
    
    echo "Python packages installed successfully!"
}

# Function to test installation
test_installation() {
    echo "Testing installation..."
    
    # Test tkinter
    python3 -c "import tkinter; print('✓ tkinter is available')" 2>/dev/null || {
        echo "✗ tkinter is not available"
        return 1
    }
    
    # Test other imports
    python3 -c "
import sys
sys.path.insert(0, 'src')
from src.shared.config import config
from src.shared.database import DatabaseManager
print('✓ Core modules imported successfully')
" 2>/dev/null || {
        echo "✗ Core modules import failed"
        return 1
    }
    
    echo "✓ Installation test passed!"
    return 0
}

# Function to run the application
run_application() {
    echo "Starting Telephonic App..."
    
    # Check if .env file exists
    if [ ! -f ".env" ]; then
        echo "Creating .env file from template..."
        cp config.env.example .env
        echo "⚠ Please edit .env file with your API keys before running the full application"
    fi
    
    # Ask user which version to run
    echo ""
    echo "Choose application version:"
    echo "1. GUI Version (requires tkinter)"
    echo "2. Console Version (works without GUI)"
    echo "3. Test Suite"
    echo "4. Demo"
    
    read -p "Enter choice (1-4): " choice
    
    case $choice in
        1)
            echo "Starting GUI version..."
            python3 main.py
            ;;
        2)
            echo "Starting console version..."
            python3 console_app.py
            ;;
        3)
            echo "Running test suite..."
            python3 test_app.py
            ;;
        4)
            echo "Running demo..."
            python3 demo.py
            ;;
        *)
            echo "Invalid choice. Starting console version..."
            python3 console_app.py
            ;;
    esac
}

# Main execution
main() {
    echo "Checking current status..."
    
    # Test if tkinter is available
    if python3 -c "import tkinter" 2>/dev/null; then
        echo "✓ tkinter is already available"
        tkinter_available=true
    else
        echo "✗ tkinter is not available"
        tkinter_available=false
    fi
    
    # Test if Python packages are installed
    if python3 -c "import pandas, twilio, openai" 2>/dev/null; then
        echo "✓ Python packages are installed"
        packages_installed=true
    else
        echo "✗ Some Python packages are missing"
        packages_installed=false
    fi
    
    echo ""
    
    # Install missing dependencies
    if [ "$tkinter_available" = false ] || [ "$packages_installed" = false ]; then
        echo "Installing missing dependencies..."
        
        if [ "$tkinter_available" = false ]; then
            install_dependencies
        fi
        
        if [ "$packages_installed" = false ]; then
            install_python_packages
        fi
        
        echo ""
        echo "Testing installation..."
        if ! test_installation; then
            echo "Installation test failed. Please check the errors above."
            exit 1
        fi
    else
        echo "All dependencies are already installed!"
    fi
    
    echo ""
    run_application
}

# Run main function
main


