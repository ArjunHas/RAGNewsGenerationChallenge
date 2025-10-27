#!/bin/bash

# RAG News Generation System - Setup Script

echo "======================================"
echo "RAG News Generation System Setup"
echo "======================================"
echo ""

# Check for required tools
echo "Checking prerequisites..."

if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed. Please install Docker first."
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose is not installed. Please install Docker Compose first."
    exit 1
fi

echo "✅ Docker and Docker Compose are installed"
echo ""

# Create necessary directories
echo "Creating directories..."
mkdir -p output logs
echo "✅ Directories created"
echo ""

# Check for API key
if [ -z "$CONGRESS_API_KEY" ]; then
    echo "⚠️  CONGRESS_API_KEY environment variable not set"
    echo "You can get a free API key from: https://api.congress.gov/"
    echo ""
    echo "To set it, run:"
    echo "  export CONGRESS_API_KEY=your_api_key_here"
    echo ""
fi

# Pull/build Docker images
echo "Building Docker images..."
docker-compose build

echo ""
echo "======================================"
echo "Setup Complete!"
echo "======================================"
echo ""
echo "Next steps:"
echo "1. Set your Congress.gov API key:"
echo "   export CONGRESS_API_KEY=your_api_key_here"
echo ""
echo "2. Start the system:"
echo "   ./run.sh"
echo ""
echo "3. Or use docker-compose directly:"
echo "   docker-compose up"
echo ""

