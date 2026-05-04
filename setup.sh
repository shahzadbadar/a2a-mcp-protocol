#!/bin/bash

# A2A Kitchen Setup Script
echo "======================================"
echo "🍳 Setting up the A2A Kitchen Demo..."
echo "======================================"

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "Creating Python virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Install dependencies
echo "Installing dependencies..."
pip install -r requirements.txt

echo "======================================"
echo "✅ Setup Complete!"
echo "To run the demo, please follow the instructions in the README.md"
echo "You will need two terminal windows to see the Waiter and Chef talking."
echo "======================================"
