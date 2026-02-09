"""MCP Server implementation."""

from typing import Any, Callable
from mcp.server import Server
from mcp.types import Tool, TextContent

from .tools import (
    create_jira_ticket,
    get_jira_metadata,
    validate_jira_fields,
    get_sharepoint_brs_link,
    save_brs_draft,
    export_brs_document,
)


class JiraBRSMCPServer:
    """MCP Server for Jira and BRS operations."""
    
    def __init__(self):
        """Initialize MCP server with tools."""
        self.server = Server("jira-brs-assistant")
        self._register_tools()
    
    def _register_tools(self):
        """Register all MCP tools."""
        
        # Tool 1: Create Jira Ticket
        @self.server.list_tools()
        async def list_tools() -> list[Tool]:
            return [
                Tool(
                    name="create_jira_ticket",
                    description="Create a Jira ticket with validated field data",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "summary": {
                                "type": "string",
                                "description": "Brief ticket description (10-255 characters)"
                            },
                            "description": {
                                "type": "string",
                                "description": "Detailed description of the issue or request"
                            },
                            "issue_type": {
                                "type": "string",
                                "enum": ["Bug", "Task", "Story", "Epic", "Subtask"],
                                "description": "Type of Jira issue"
                            },
                            "priority": {
                                "type": "string",
                                "enum": ["Highest", "High", "Medium", "Low", "Lowest"],
                                "description": "Priority level"
                            },
                            "components": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "Optional component names"
                            },
                            "labels": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "Optional label tags"
                            }
                        },
                        "required": ["summary", "description", "issue_type", "priority"]
                    }
                ),
                Tool(
                    name="get_jira_metadata",
                    description="Get available Jira field options (issue types, priorities, components)",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "project_key": {
                                "type": "string",
                                "description": "Jira project key (optional)"
                            }
                        }
                    }
                ),
                Tool(
                    name="validate_jira_fields",
                    description="Validate Jira ticket fields before submission",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "fields": {
                                "type": "object",
                                "description": "Fields to validate"
                            },
                            "project_key": {
                                "type": "string",
                                "description": "Jira project key (optional)"
                            }
                        },
                        "required": ["fields"]
                    }
                ),
                Tool(
                    name="get_sharepoint_brs_link",
                    description="Get the SharePoint link to the BRS template",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "template_type": {
                                "type": "string",
                                "description": "Optional specific template variant"
                            }
                        }
                    }
                ),
                Tool(
                    name="save_brs_draft",
                    description="Save a BRS draft to storage",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "draft_id": {
                                "type": "string",
                                "description": "Draft identifier (optional, will be generated if not provided)"
                            },
                            "title": {
                                "type": "string",
                                "description": "BRS document title"
                            },
                            "sections": {
                                "type": "object",
                                "description": "BRS sections with content"
                            }
                        },
                        "required": ["title", "sections"]
                    }
                ),
                Tool(
                    name="export_brs_document",
                    description="Export a completed BRS in the requested format",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "draft_id": {
                                "type": "string",
                                "description": "Draft identifier"
                            },
                            "format": {
                                "type": "string",
                                "enum": ["markdown", "docx", "pdf"],
                                "description": "Export format"
                            },
                            "include_metadata": {
                                "type": "boolean",
                                "description": "Whether to include metadata (default: true)"
                            }
                        },
                        "required": ["draft_id", "format"]
                    }
                )
            ]
        
        @self.server.call_tool()
        async def call_tool(name: str, arguments: dict[str, Any]) -> list[TextContent]:
            """Handle tool calls."""
            
            # Extract user context if provided
            user_id = arguments.pop("user_id", "anonymous")
            session_id = arguments.pop("session_id", "default")
            
            # Route to appropriate tool
            tool_map: dict[str, Callable] = {
                "create_jira_ticket": lambda: create_jira_ticket(arguments, user_id, session_id),
                "get_jira_metadata": lambda: get_jira_metadata(
                    arguments.get("project_key"), user_id, session_id
                ),
                "validate_jira_fields": lambda: validate_jira_fields(
                    arguments.get("fields", {}), 
                    arguments.get("project_key"),
                    user_id,
                    session_id
                ),
                "get_sharepoint_brs_link": lambda: get_sharepoint_brs_link(
                    arguments.get("template_type"), user_id, session_id
                ),
                "save_brs_draft": lambda: save_brs_draft(arguments, user_id, session_id),
                "export_brs_document": lambda: export_brs_document(arguments, user_id, session_id),
            }
            
            if name not in tool_map:
                return [TextContent(
                    type="text",
                    text=f"Unknown tool: {name}"
                )]
            
            # Execute tool
            result = tool_map[name]()
            
            # Return result as text content
            return [TextContent(
                type="text",
                text=result.model_dump_json(by_alias=True)
            )]
    
    async def run(self):
        """Run the MCP server."""
        await self.server.run()
