"""
🤖 Simple Agno Agent with Memory & Tools
=========================================
A terminal-based conversational agent that:
  - Remembers user-provided data across messages (name, preferences, etc.)
  - Has custom tools (current time, simple math)
  - Persists memory to a local SQLite database
  - Supports multi-session recall

Usage:
  python agent.py
"""

import os
import sys
from datetime import datetime

from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

from agno.agent import Agent
from agno.models.google import Gemini
from agno.db.sqlite import SqliteDb


# ─── Custom Tools ────────────────────────────────────────────────────────────

def get_current_time() -> str:
    """Get the current date and time.

    Returns:
        str: The current date and time in a human-readable format.
    """
    now = datetime.now()
    return now.strftime("📅 %A, %B %d, %Y — 🕐 %I:%M:%S %p")


def calculate(expression: str) -> str:
    """Evaluate a simple math expression safely.

    Args:
        expression (str): A mathematical expression to evaluate, e.g. '2 + 3 * 4'

    Returns:
        str: The result of the calculation.
    """
    try:
        # Only allow safe math operations
        allowed_chars = set("0123456789+-*/.(). ")
        if not all(c in allowed_chars for c in expression):
            return "❌ Error: Only basic math operations (+, -, *, /) are allowed."
        result = eval(expression)  # safe because we filtered characters
        return f"🧮 {expression} = {result}"
    except Exception as e:
        return f"❌ Error evaluating expression: {e}"


# ─── Agent Setup ─────────────────────────────────────────────────────────────

def create_agent() -> Agent:
    """Create and configure the Agno agent with memory and tools."""

    # Check for API key
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key or api_key == "AIza-your-api-key-here":
        print("\n" + "=" * 60)
        print("⚠️  GOOGLE_API_KEY not found!")
        print("=" * 60)
        print("Please set your Google API key:")
        print("  1. Open the .env file in this folder")
        print("  2. Replace 'AIza-your-api-key-here' with your actual key")
        print("  3. Get a free key at: https://aistudio.google.com/app/apikey")
        print("=" * 60 + "\n")
        sys.exit(1)

    # Setup SQLite database for persistent memory
    db = SqliteDb(
        db_file="agent_memory.db",
    )

    # Create the agent
    agent = Agent(
        # Model configuration
        model=Gemini(id="gemini-2.5-flash"),

        # Agent identity
        name="Priya's Assistant",
        id="memory-agent",
        description="A friendly assistant that remembers everything you tell it.",
        instructions=[
            "You are a friendly, helpful assistant with excellent memory.",
            "When a user tells you personal information (name, preferences, etc.), "
            "acknowledge it warmly and remember it for future conversations.",
            "When asked about previously shared information, recall it accurately.",
            "Use the tools available to you when relevant (time, calculations).",
            "Keep your responses concise but warm and personable.",
            "If you don't know something the user hasn't told you, say so honestly.",
        ],

        # Memory configuration — this is the key feature!
        db=db,
        enable_user_memories=True,   # Automatically extract & store memories
        add_memories_to_context=True, # Add stored memories to agent context
        num_history_runs=5,           # Remember last 5 conversation turns in context
        add_history_to_context=True,  # Include chat history in context

        # Tools
        tools=[get_current_time, calculate],

        # Output settings
        markdown=True,
    )

    return agent


# ─── Terminal Chat Loop ──────────────────────────────────────────────────────

def print_banner():
    """Print a nice welcome banner."""
    banner = """
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║   🤖  AGNO MEMORY AGENT                                     ║
║   ─────────────────────────────                              ║
║   I remember everything you tell me!                         ║
║                                                              ║
║   💡 Try saying:                                             ║
║      • "My name is Priya"                                    ║
║      • "What is my name?"                                    ║
║      • "I love Python programming"                           ║
║      • "What time is it?"                                    ║
║      • "Calculate 42 * 17 + 3"                               ║
║                                                              ║
║   Type 'quit' or 'exit' to leave                             ║
║   Type 'memories' to see stored memories                     ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
    """
    print(banner)


def main():
    """Main entry point — runs the interactive terminal chat loop."""
    print_banner()

    agent = create_agent()
    user_id = "default_user"

    print("🟢 Agent is ready! Start chatting...\n")

    while True:
        try:
            # Get user input
            user_input = input("👤 You: ").strip()

            # Handle empty input
            if not user_input:
                continue

            # Handle exit commands
            if user_input.lower() in ("quit", "exit", "bye", "q"):
                print("\n👋 Goodbye! I'll remember everything for next time.\n")
                break

            # Handle memory inspection
            if user_input.lower() == "memories":
                print("\n📝 Stored Memories:")
                print("─" * 40)
                try:
                    memories = agent.get_user_memories(user_id=user_id)
                    if memories:
                        for i, mem in enumerate(memories, 1):
                            print(f"  {i}. {mem.memory}")
                    else:
                        print("  No memories stored yet.")
                except Exception as e:
                    print(f"  Could not retrieve memories: {e}")
                print("─" * 40 + "\n")
                continue

            # Send message to agent and get response
            print()  # spacing
            agent.print_response(
                user_input,
                user_id=user_id,
                stream=True,
            )
            print()  # spacing after response

        except KeyboardInterrupt:
            print("\n\n👋 Goodbye! I'll remember everything for next time.\n")
            break
        except Exception as e:
            print(f"\n❌ Error: {e}\n")


if __name__ == "__main__":
    main()
