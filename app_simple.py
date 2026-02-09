"""Simplified Gradio interface - minimal version."""

import asyncio
import os
from dotenv import load_dotenv
import gradio as gr

from src.agent import JiraBRSAgent

# Load environment variables
load_dotenv()

# Global agent instance
agent = JiraBRSAgent(user_id="demo_user")


async def chat(message: str, history: list) -> tuple:
    """Process chat message."""
    if not message.strip():
        return history, ""
    
    # Add user message
    history.append([message, None])
    
    try:
        # Get response
        response = await agent.process_message(message)
        history[-1][1] = response
    except Exception as e:
        history[-1][1] = f"Error: {str(e)}"
    
    return history, ""


def chat_wrapper(message, history):
    """Sync wrapper for async chat."""
    return asyncio.run(chat(message, history))


# Create interface
with gr.Blocks(title="Jira & BRS Assistant") as demo:
    gr.Markdown("# 🤖 Jira & BRS Client Assistant")
    gr.Markdown("I can help you create Jira tickets and complete BRS documents!")
    
    chatbot = gr.Chatbot(height=400)
    msg = gr.Textbox(placeholder="Type your message here...")
    
    with gr.Row():
        submit = gr.Button("Send", variant="primary")
        clear = gr.Button("Clear")
    
    submit.click(chat_wrapper, [msg, chatbot], [chatbot, msg])
    msg.submit(chat_wrapper, [msg, chatbot], [chatbot, msg])
    clear.click(lambda: ([], ""), outputs=[chatbot, msg])


if __name__ == "__main__":
    demo.launch(server_port=7860)
