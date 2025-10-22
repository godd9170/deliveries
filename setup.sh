#!/bin/bash

# Setup script for Delivery Route Optimizer
echo "🚚 Setting up Delivery Route Optimizer..."

# Check if uv is installed
if ! command -v uv &> /dev/null; then
    echo "❌ uv is not installed. Installing uv..."
    curl -LsSf https://astral.sh/uv/install.sh | sh
    source ~/.bashrc 2>/dev/null || source ~/.zshrc 2>/dev/null || true
    
    if ! command -v uv &> /dev/null; then
        echo "❌ Failed to install uv. Please install it manually:"
        echo "   curl -LsSf https://astral.sh/uv/install.sh | sh"
        exit 1
    fi
fi

echo "✅ uv found: $(uv --version)"

# Create virtual environment and install dependencies
echo "Creating virtual environment and installing dependencies..."
uv sync

if [ $? -eq 0 ]; then
    echo "✅ Dependencies installed successfully with uv"
else
    echo "❌ Failed to install dependencies with uv"
    exit 1
fi

# Create .env file if it doesn't exist
if [ ! -f .env ]; then
    echo "Creating .env configuration file..."
    cp .env.example .env
    echo "📝 Please edit .env file with your API credentials"
else
    echo "✅ .env file already exists"
fi

# Create output directory
mkdir -p output
echo "✅ Output directory created"

echo ""
echo "🎉 Setup complete!"
echo ""
echo "Next steps:"
echo "1. Edit .env file with your API credentials"
echo "2. Run the demo: uv run demo.py"
echo "3. Or run with real data: uv run delivery_optimizer.py --date 2025-10-22"
echo ""
echo "For help: uv run delivery_optimizer.py --help"
echo ""
echo "💡 To activate the virtual environment manually:"
echo "   source .venv/bin/activate"