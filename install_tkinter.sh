#!/bin/bash

# Script to install tkinter and other system dependencies for Telephonic App

echo "Installing system dependencies for Telephonic App..."

# Update package list
echo "Updating package list..."
apt update

# Install tkinter
echo "Installing python3-tk..."
apt install -y python3-tk

# Install portaudio for PyAudio
echo "Installing portaudio development libraries..."
apt install -y portaudio19-dev

# Install other useful packages
echo "Installing additional dependencies..."
apt install -y python3-dev build-essential

echo "Installation complete!"
echo ""
echo "Now you can run:"
echo "  pip3 install pyaudio"
echo "  python3 main.py"


