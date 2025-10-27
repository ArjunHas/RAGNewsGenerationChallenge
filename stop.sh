#!/bin/bash

# RAG News Generation System - Stop Script

echo "======================================"
echo "Stopping RAG News Generation System"
echo "======================================"
echo ""

# Stop all containers
docker-compose down

echo ""
echo "✅ All services stopped"
echo ""

