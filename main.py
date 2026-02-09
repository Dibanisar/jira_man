"""Main entry point for the Jira & BRS Client Assistant."""

import asyncio
import os
from dotenv import load_dotenv

from src.agent import JiraBRSAgent


async def main():
    """Run the interactive agent."""
    # Load environment variables
    load_dotenv()
    
    # Check for required environment variables
    required_vars = ["OPENAI_API_KEY", "JIRA_URL", "JIRA_EMAIL", "JIRA_API_TOKEN"]
    missing_vars = [var for var in required_vars if not os.getenv(var)]
    
    if missing_vars:
        print("❌ Missing required environment variables:")
        for var in missing_vars:
            print(f"   - {var}")
        print("\nPlease set these in your .env file (see .env.example)")
        return
    
    # Initialize agent
    print("🤖 Jira & BRS Client Assistant")
    print("=" * 50)
    print("I can help you:")
    print("  • Create Jira tickets (bugs, tasks, stories)")
    print("  • Complete Business Requirements Specifications")
    print("  • Answer questions about the process")
    print("\nType 'quit' or 'exit' to end the conversation")
    print("=" * 50)
    print()
    
    agent = JiraBRSAgent(user_id="demo_user")
    
    # Interactive loop
    while True:
        try:
            user_input = input("You: ").strip()
            
            if not user_input:
                continue
            
            if user_input.lower() in ["quit", "exit", "bye"]:
                print("\n👋 Thanks for using the Jira & BRS Client Assistant!")
                break
            
            # Process message
            response = await agent.process_message(user_input)
            print(f"\nAssistant: {response}\n")
        
        except KeyboardInterrupt:
            print("\n\n👋 Thanks for using the Jira & BRS Client Assistant!")
            break
        except Exception as e:
            print(f"\n❌ Error: {e}\n")


if __name__ == "__main__":
    asyncio.run(main())
