#!/bin/bash

echo "🚀 Setting up AI Code Explainer..."

# Check prerequisites
command -v python3 >/dev/null 2>&1 || { echo "Python 3 is required but not installed. Aborting."; exit 1; }
command -v node >/dev/null 2>&1 || { echo "Node.js is required but not installed. Aborting."; exit 1; }
command -v docker >/dev/null 2>&1 || { echo "Docker is required but not installed. Aborting."; exit 1; }

# Create virtual environment
echo "📦 Setting up Python virtual environment..."
cd backend
python3 -m venv venv
source venv/bin/activate

# Install Python dependencies
echo "📥 Installing Python dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

# Create necessary directories
echo "📁 Creating directories..."
mkdir -p data/raw
mkdir -p data/processed
mkdir -p data/models_storage

# Install extension dependencies
echo "📥 Installing extension dependencies..."
cd ../extension/vscode
npm install

# Build extension
echo "🔨 Building VS Code extension..."
npm run compile

echo "✅ Setup complete!"
echo ""
echo "To run the project:"
echo "1. Start backend: cd backend && source venv/bin/activate && uvicorn app.main:app --reload"
echo "2. Or use Docker: docker-compose up"
echo "3. For VS Code extension: Press F5 in VS Code with extension/vscode folder open"