import asyncio
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_groq import ChatGroq
from langchain.agents import create_agent
import os


async def run_weather_agent():
    print("=" * 60)
    print("🌤️  Open-Meteo AI Agent")
    print("=" * 60)

    server_config = {
        "open_meteo_weather": {
            "command": "python",
            "args": ["C:/Users/hp/Desktop/Open-Meteo/server.py"],
            "transport": "stdio",
        }
    }

    print("\n🔌 Connecting to MCP server...")

    mcp_client = MultiServerMCPClient(server_config)
    tools = await mcp_client.get_tools()

    print(f"✅ Connected! ({len(tools)} tools loaded)\n")

    print("Available tools:")
    for tool in tools:
        print(f"   • {tool.name}")

    llm = ChatGroq(
        model="qwen/qwen3-32b",
        api_key = os.getenv("GROQ_API_KEY")   # Replace with your API key
    )

    agent = create_agent(
    llm,
    tools,
    system_prompt="""
You are a weather assistant.

Rules:

- Use the minimum number of tools needed.
- Usually only ONE tool is enough.
- Never call every available tool.
- Never call tools that are not provided.
- Never use brave_search.
- After obtaining the requested information, immediately answer the user.
"""
)

    MAX_QUESTIONS = 5
    question_count = 0

    while question_count < MAX_QUESTIONS:

        print("\n" + "-" * 60)
        print(f"Question {question_count + 1}/{MAX_QUESTIONS}")

        user_query = input("👤 You: ").strip()

        if user_query.lower() in ["exit", "quit"]:
            print("\n👋 Goodbye!")
            return

        question_count += 1

        inputs = {
            "messages": [
                ("user", user_query)
            ]
        }

        final_answer = None

        try:
            async for chunk in agent.astream(inputs, stream_mode="values"):

                last_message = chunk["messages"][-1]
                message_type = type(last_message).__name__

                if message_type == "AIMessage":

                    if getattr(last_message, "tool_calls", None):

                        for tool_call in last_message.tool_calls:
                            print(
                                f"\n🤖 AI decided to use tool: {tool_call['name']}"
                            )
                            print(f"   Arguments: {tool_call['args']}")

                    elif last_message.content:
                        final_answer = last_message.content

                elif message_type == "ToolMessage":

                    print("\n🛠️ Tool Result:")

                    if isinstance(last_message.content, list):
                        for item in last_message.content:
                            if isinstance(item, dict):
                                print("   " + item.get("text", str(item)))
                            else:
                                print("   " + str(item))
                    else:
                        print("   " + str(last_message.content))

            print("\n🤖 Final Answer:")

            if final_answer:
                print(final_answer)
            else:
                print("No final response generated.")

        except Exception as e:
            print(f"\n❌ Error: {e}")

    print("\n" + "=" * 60)
    print("✅ You have reached the maximum of 5 questions.")
    print("👋 Thank you for using the Open-Meteo AI Agent!")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(run_weather_agent())