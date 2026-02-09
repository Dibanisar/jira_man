# Jira & BRS Client Assistant

An AI-powered conversational assistant that helps external clients create Jira tickets and complete Business Requirements Specifications (BRS) through guided conversations.

## Features

- **Jira Ticket Assistant**: Conversational guidance for creating valid Jira tickets with validation
- **BRS Facilitator**: Step-by-step guidance through all BRS sections
- **Secure Integration**: MCP (Model Context Protocol) servers for external system access
- **Audit Logging**: Comprehensive tracking of all operations
- **Error Handling**: Robust retry logic with circuit breakers

## Architecture

The system uses:
- **LangGraph** for agent orchestration and state management
- **OpenAI** as the LLM provider
- **MCP Servers** for Jira and SharePoint integration
- **Pydantic** for data validation
- **Hypothesis** for property-based testing

## Project Structure

```
.
├── src/
│   ├── models/           # Data models (Jira, BRS, conversation state)
│   ├── mcp/              # MCP server implementation
│   ├── agent/            # LangGraph agent logic
│   ├── validation/       # Field and content validators
│   └── utils/            # Error handling, retry logic, audit logging
├── tests/                # Unit and property-based tests
├── requirements.txt      # Python dependencies
└── .env.example          # Environment variable template
```

## Setup

1. **Clone the repository**

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment variables**
   ```bash
   cp .env.example .env
   # Edit .env with your credentials
   ```

4. **Set up Jira API token**
   - Go to https://id.atlassian.com/manage-profile/security/api-tokens
   - Create a new API token
   - Add to `.env` as `JIRA_API_TOKEN`

5. **Configure SharePoint** (if using)
   - Set up Azure AD app registration
   - Add credentials to `.env`

## Usage

### Option 1: Web Interface (Recommended)

Launch the Gradio web interface:
```bash
python app.py
```

Then open your browser to: http://localhost:7860

### Option 2: Command Line

Run the interactive CLI:
```bash
python main.py
```

### Option 3: Python API

```python
from src.agent import JiraBRSAgent

# Initialize agent
agent = JiraBRSAgent()

# Start conversation
response = await agent.process_message("I need to log a bug")
print(response)
```

## Testing

Run unit tests:
```bash
pytest tests/
```

Run property-based tests:
```bash
pytest tests/ -m property
```

## Environment Variables

See `.env.example` for all required configuration:

- `OPENAI_API_KEY`: OpenAI API key
- `JIRA_URL`: Your Jira instance URL
- `JIRA_EMAIL`: Your Jira email
- `JIRA_API_TOKEN`: Jira API token
- `JIRA_PROJECT_KEY`: Default project key
- `SHAREPOINT_SITE_URL`: SharePoint site URL
- `LOG_LEVEL`: Logging level (INFO, DEBUG, etc.)

## Security

- All credentials are loaded from environment variables
- No credentials are logged or exposed in responses
- Error messages are sanitized before being shown to users
- Audit logs track all operations without sensitive data

## License

MIT
