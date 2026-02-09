@echo off
REM Launch Gradio web interface

echo 🚀 Launching Jira ^& BRS Client Assistant Web Interface
echo =======================================================

REM Check if .env file exists
if not exist .env (
    echo ⚠️  .env file not found!
    echo Please copy .env.example to .env and fill in your credentials
    exit /b 1
)

REM Launch Gradio
echo.
echo Starting web interface...
echo The interface will be available at: http://localhost:7860
echo.
echo Press Ctrl+C to stop the server
echo.

python app.py
