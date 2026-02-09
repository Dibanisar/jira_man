"""Gradio web interface for Jira & BRS Client Assistant."""

import asyncio
import os
from datetime import datetime
from dotenv import load_dotenv
import gradio as gr

from src.agent import JiraBRSAgent

# Load environment variables
load_dotenv()


class GradioInterface:
    """Gradio interface wrapper for the assistant."""
    
    def __init__(self):
        self.agents = {}  # Store agents per session
        self.check_environment()
    
    def check_environment(self):
        """Check if required environment variables are set."""
        required_vars = ["OPENAI_API_KEY", "JIRA_URL", "JIRA_EMAIL", "JIRA_API_TOKEN"]
        missing_vars = [var for var in required_vars if not os.getenv(var)]
        
        if missing_vars:
            print("⚠️  Warning: Missing environment variables:")
            for var in missing_vars:
                print(f"   - {var}")
            print("\nThe assistant will run in demo mode with limited functionality.")
            print("Please set these in your .env file for full functionality.\n")
    
    def get_or_create_agent(self, session_id: str) -> JiraBRSAgent:
        """Get existing agent or create new one for session."""
        if session_id not in self.agents:
            self.agents[session_id] = JiraBRSAgent(user_id=session_id)
        return self.agents[session_id]
    
    async def chat(self, message: str, history: list, session_id: str) -> tuple:
        """
        Process chat message and return response.
        
        Args:
            message: User's message
            history: Chat history
            session_id: Session identifier
        
        Returns:
            Tuple of (updated_history, empty_string)
        """
        if not message.strip():
            return history, ""
        
        # Get agent for this session
        agent = self.get_or_create_agent(session_id)
        
        # Add user message to history
        history.append([message, None])
        
        try:
            # Get response from agent
            response = await agent.process_message(message)
            
            # Update history with response
            history[-1][1] = response
        
        except Exception as e:
            error_message = f"I encountered an error: {str(e)}\n\nPlease try again or rephrase your request."
            history[-1][1] = error_message
        
        return history, ""
    
    def reset_conversation(self, session_id: str) -> tuple:
        """Reset the conversation for a session."""
        if session_id in self.agents:
            self.agents[session_id].reset()
        return [], "Conversation reset! How can I help you today?"
    
    def create_interface(self):
        """Create and configure the Gradio interface."""
        
        # Custom CSS for better styling
        custom_css = """
        .gradio-container {
            font-family: 'Inter', sans-serif;
        }
        .chat-message {
            padding: 10px;
            border-radius: 8px;
        }
        #component-0 {
            max-width: 1200px;
            margin: 0 auto;
        }
        """
        
        with gr.Blocks(
            title="Jira & BRS Client Assistant",
            theme=gr.themes.Soft(),
            css=custom_css
        ) as interface:
            
            # Session state
            session_id = gr.State(value=lambda: f"session_{datetime.now().timestamp()}")
            
            # Header
            gr.Markdown(
                """
                # 🤖 Jira & BRS Client Assistant
                
                I can help you with:
                - **Creating Jira Tickets** - Bug reports, tasks, feature requests
                - **Completing BRS Documents** - Step-by-step requirements documentation
                - **Answering Questions** - About the process and best practices
                
                Just tell me what you need!
                """
            )
            
            # Main chat interface
            with gr.Row():
                with gr.Column(scale=4):
                    chatbot = gr.Chatbot(
                        label="Conversation",
                        height=500,
                        show_label=False,
                        avatar_images=(None, "🤖"),
                        bubble_full_width=False,
                    )
                    
                    with gr.Row():
                        msg = gr.Textbox(
                            label="Your message",
                            placeholder="Type your message here... (e.g., 'I need to log a bug')",
                            show_label=False,
                            scale=4,
                        )
                        submit_btn = gr.Button("Send", variant="primary", scale=1)
                    
                    with gr.Row():
                        clear_btn = gr.Button("🔄 New Conversation", size="sm")
                        examples_btn = gr.Button("💡 Show Examples", size="sm")
                
                # Sidebar with info
                with gr.Column(scale=1):
                    gr.Markdown(
                        """
                        ### Quick Start
                        
                        **For Jira Tickets:**
                        - "I need to log a bug"
                        - "Create a task"
                        - "Report an issue"
                        
                        **For BRS:**
                        - "Help me with a BRS"
                        - "I need requirements documentation"
                        - "Start a BRS document"
                        
                        **For Help:**
                        - "What is a BRS?"
                        - "How do I create a ticket?"
                        - "What information do you need?"
                        """
                    )
                    
                    # Status indicator
                    status = gr.Markdown("✅ **Status:** Ready")
            
            # Examples section (initially hidden)
            with gr.Accordion("Example Conversations", open=False) as examples_accordion:
                gr.Examples(
                    examples=[
                        ["I need to log a bug with the login page"],
                        ["Help me create a BRS document for a new feature"],
                        ["What's the difference between a bug and a task?"],
                        ["I want to report that the payment system is down"],
                        ["Guide me through creating requirements documentation"],
                    ],
                    inputs=msg,
                    label="Try these examples:"
                )
            
            # Footer
            gr.Markdown(
                """
                ---
                💡 **Tip:** Be conversational! I'll ask follow-up questions to gather all the information I need.
                
                🔒 **Privacy:** Your conversations are private and credentials are never exposed.
                """
            )
            
            # Event handlers
            def chat_wrapper(message, history, session):
                """Wrapper to run async chat function."""
                return asyncio.run(self.chat(message, history, session))
            
            def reset_wrapper(session):
                """Wrapper for reset function."""
                return self.reset_conversation(session)
            
            # Submit on button click or Enter key
            submit_btn.click(
                fn=chat_wrapper,
                inputs=[msg, chatbot, session_id],
                outputs=[chatbot, msg],
            )
            
            msg.submit(
                fn=chat_wrapper,
                inputs=[msg, chatbot, session_id],
                outputs=[chatbot, msg],
            )
            
            # Clear conversation
            clear_btn.click(
                fn=reset_wrapper,
                inputs=[session_id],
                outputs=[chatbot, status],
            )
            
            # Show examples
            examples_btn.click(
                fn=lambda: gr.Accordion(open=True),
                outputs=[examples_accordion],
            )
        
        return interface


def main():
    """Launch the Gradio interface."""
    print("🚀 Starting Jira & BRS Client Assistant...")
    print("=" * 60)
    
    # Create interface
    gradio_interface = GradioInterface()
    interface = gradio_interface.create_interface()
    
    # Launch
    interface.launch(
        server_name="0.0.0.0",  # Allow external access
        server_port=7860,
        share=False,  # Set to True to create a public link
        show_error=True,
    )


if __name__ == "__main__":
    main()
