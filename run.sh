#!/bin/bash

# RAG News Generation System - Run Script

echo "======================================"
echo "RAG News Generation Pipeline"
echo "======================================"
echo ""

# Check for API key
if [ -z "$CONGRESS_API_KEY" ]; then
    echo "❌ CONGRESS_API_KEY not set!"
    echo "Please set your Congress.gov API key:"
    echo "  export CONGRESS_API_KEY=your_api_key_here"
    echo ""
    echo "Get a free key at: https://api.congress.gov/"
    exit 1
fi

# Start services
echo "Starting services..."
echo ""

# Start infrastructure (Redpanda + Ollama) first
echo "Starting Redpanda (Kafka) and Ollama (LLM)..."
docker-compose up -d redpanda ollama

echo "Waiting for services to be ready..."
sleep 10

# Pull LLM model if needed
echo "Pulling LLM model (this may take a few minutes on first run)..."
docker exec rag-news-ollama ollama pull llama3.2:3b

echo ""
echo "Starting workers and controller..."
docker-compose up

echo ""
echo "======================================"
echo "Pipeline Complete!"
echo "======================================"
echo ""
echo "Check output/articles.json for generated articles"
echo "Check logs/ directory for detailed logs"
echo ""

