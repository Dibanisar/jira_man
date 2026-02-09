#!/bin/bash
# Launch Gradio web interface

echo "🚀 Launching Jira & BRS Client Assistant Web Interface"
echo "======================================================="

# Check if virtual environment is activated
if [[ -z "$VIRTUAL_ENV" ]]; then
    echo "⚠️  Virtual environment not activated!"
    echo "Please run: source venv_jira/bin/activate"
    echo "Or on Windows: venv_jira\\Scripts\\activate"
    exit 1
fi

# Check if .env file exists
if [ ! -f .env ]; then
    echo "⚠️  .env file not found!"
    echo "Please copy .env.example to .env and fill in your credentials"
    exit 1
fi

# Launch Gradio
echo ""
echo "Starting web interface..."
echo "The interface will be available at: http://localhost:7860"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

python app.py
