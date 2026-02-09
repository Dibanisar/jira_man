# Gradio Web Interface Guide

## Overview

The Jira & BRS Client Assistant includes a beautiful web interface built with Gradio, making it easy for users to interact with the assistant through their browser.

## Features

### 🎨 User Interface
- **Clean Chat Interface** - Familiar chat-style interaction
- **Session Management** - Each user gets their own conversation context
- **Example Prompts** - Quick-start examples for common tasks
- **Responsive Design** - Works on desktop and mobile
- **Real-time Responses** - Streaming conversation updates

### 🔧 Functionality
- **Jira Ticket Creation** - Guided ticket creation workflow
- **BRS Completion** - Step-by-step requirements documentation
- **Context Retention** - Remembers previous messages in conversation
- **Error Handling** - User-friendly error messages
- **Conversation Reset** - Start fresh anytime

## Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure Environment
Make sure your `.env` file is set up with credentials:
```bash
OPENAI_API_KEY=your_key_here
JIRA_URL=https://your-company.atlassian.net
JIRA_EMAIL=your-email@company.com
JIRA_API_TOKEN=your_token_here
JIRA_PROJECT_KEY=PROJ
```

### 3. Launch Interface

**Option A: Full Interface (Recommended)**
```bash
python app.py
```

**Option B: Simple Interface**
```bash
python app_simple.py
```

**Option C: Using Scripts**
```bash
# Unix/Mac/Linux
bash scripts/run_gradio.sh

# Windows
scripts\run_gradio.bat
```

### 4. Open Browser
Navigate to: http://localhost:7860

## Interface Components

### Main Chat Area
- **Chatbot Display** - Shows conversation history
- **Message Input** - Type your messages here
- **Send Button** - Submit your message
- **New Conversation** - Reset and start fresh

### Sidebar
- **Quick Start Guide** - Example prompts to get started
- **Status Indicator** - Shows system status
- **Help Text** - Contextual help and tips

### Example Prompts
Click "Show Examples" to see:
- "I need to log a bug with the login page"
- "Help me create a BRS document for a new feature"
- "What's the difference between a bug and a task?"
- "I want to report that the payment system is down"
- "Guide me through creating requirements documentation"

## Usage Examples

### Creating a Jira Ticket

1. **Start the conversation:**
   ```
   User: I need to log a bug
   ```

2. **Assistant guides you:**
   ```
   Assistant: I'll help you create a bug report. What's the issue you're experiencing?
   ```

3. **Provide details:**
   ```
   User: The login page doesn't work on mobile devices
   ```

4. **Continue the conversation:**
   - Assistant asks for more details
   - You provide information
   - Assistant validates and confirms
   - Ticket is created automatically

### Completing a BRS

1. **Start BRS workflow:**
   ```
   User: Help me with a BRS document
   ```

2. **Assistant guides through sections:**
   - Business Overview
   - Problem Statement
   - Objectives
   - And more...

3. **Export when complete:**
   - Assistant offers export options
   - Choose format (Markdown, DOCX)
   - Download your document

## Configuration Options

### Port Configuration
Change the port in `app.py`:
```python
interface.launch(
    server_port=7860,  # Change this
)
```

### Public Sharing
Enable public link (for demos):
```python
interface.launch(
    share=True,  # Creates a public URL
)
```

### Authentication
Add authentication (for production):
```python
interface.launch(
    auth=("username", "password"),
)
```

### Custom Theme
Modify the theme in `app.py`:
```python
gr.Blocks(
    theme=gr.themes.Soft(),  # Try: Base, Monochrome, Glass
)
```

## Advanced Features

### Session Management
Each user gets a unique session:
```python
session_id = gr.State(value=lambda: f"session_{datetime.now().timestamp()}")
```

### Conversation History
History is maintained per session:
```python
self.agents[session_id] = JiraBRSAgent(user_id=session_id)
```

### Custom Styling
Add custom CSS:
```python
custom_css = """
.gradio-container {
    font-family: 'Inter', sans-serif;
}
"""
```

## Deployment

### Local Development
```bash
python app.py
```

### Production Deployment

**Option 1: Docker**
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY . .
RUN pip install -r requirements.txt
CMD ["python", "app.py"]
```

**Option 2: Cloud Platforms**
- **Hugging Face Spaces** - Free hosting for Gradio apps
- **AWS/Azure/GCP** - Deploy as container or serverless
- **Heroku** - Simple deployment with Procfile

### Hugging Face Spaces Deployment
1. Create a new Space on Hugging Face
2. Upload your code
3. Add `requirements.txt`
4. Set environment variables in Space settings
5. Your app is live!

## Troubleshooting

### Issue: Port Already in Use
```bash
# Change port in app.py or kill existing process
lsof -ti:7860 | xargs kill -9  # Mac/Linux
netstat -ano | findstr :7860   # Windows
```

### Issue: Environment Variables Not Loading
```bash
# Make sure .env file exists
ls -la .env

# Check if python-dotenv is installed
pip install python-dotenv
```

### Issue: Slow Responses
- Check OpenAI API rate limits
- Verify internet connection
- Check Jira API connectivity

### Issue: Conversation Not Persisting
- Session management is in-memory
- For persistence, add database storage
- See `src/config/production.py` for examples

## Customization

### Add Custom Branding
```python
gr.Markdown(
    """
    # 🏢 Your Company Name
    ## Jira & BRS Assistant
    """
)
```

### Add File Upload
```python
file_upload = gr.File(label="Upload attachment")
```

### Add Dropdown for Project Selection
```python
project = gr.Dropdown(
    choices=["Project A", "Project B"],
    label="Select Project"
)
```

### Add Analytics
```python
def log_interaction(message, response):
    # Log to analytics service
    analytics.track("message_sent", {
        "message_length": len(message),
        "response_length": len(response)
    })
```

## Performance Tips

1. **Enable Caching** - Cache LLM responses for common queries
2. **Use Async** - Already implemented for better performance
3. **Limit History** - Trim old messages to reduce memory
4. **Add Rate Limiting** - Prevent abuse in production

## Security Considerations

1. **Authentication** - Add auth for production
2. **Rate Limiting** - Prevent DoS attacks
3. **Input Validation** - Already implemented
4. **HTTPS** - Use reverse proxy (nginx) with SSL
5. **Environment Variables** - Never commit `.env` file

## Resources

- [Gradio Documentation](https://gradio.app/docs/)
- [Gradio Themes](https://gradio.app/theming-guide/)
- [Deployment Guide](https://gradio.app/sharing-your-app/)
- [Custom Components](https://gradio.app/custom-components/)
