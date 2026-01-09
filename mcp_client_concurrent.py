# mcp_client_concurrent.py
import asyncio
import os
from dotenv import load_dotenv

from openai import AzureOpenAI
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

# Load environment variables from .env
load_dotenv()

# -------------------------------
# Azure OpenAI client setup
# -------------------------------
client = AzureOpenAI(
    api_key=os.getenv("AZURE_OPENAI_API_KEY"),
    azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
    api_version=os.getenv("AZURE_OPENAI_API_VERSION"),
)

# -------------------------------
# Helper function to call a tool
# -------------------------------
async def call_tool(session, name, arguments):
    """
    Call an MCP tool and safely extract its result.
    """
    result = await session.call_tool(name=name, arguments=arguments)

    # Try structuredContent first (preferred)
    value = None
    if hasattr(result, "structuredContent") and isinstance(result.structuredContent, dict):
        value = result.structuredContent.get("result")
    # Fallback to text content
    elif hasattr(result, "content") and result.content:
        try:
            value = result.content[0].text
        except Exception:
            value = str(result.content[0])

    return name, value

# -------------------------------
# Main async function
# -------------------------------
async def main():
    # MCP server run configuration
    server_params = StdioServerParameters(
        command="python",
        args=["mcp_server.py"],  # MCP server file
    )

    # Connect to MCP server via stdio
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            # Initialize MCP handshake
            await session.initialize()

            # -------------------------------
            # List all available tools
            # -------------------------------
            resp = await session.list_tools()
            print("Available tools/APIs:")
            for tool in resp.tools:
                # tool is a Pydantic object, use attributes directly
                name = getattr(tool, "name", "unknown_tool")
                desc = getattr(tool, "description", "No metadata provided")
                print(f" - {name}: {desc}")

            # -------------------------------
            # Define tools to call concurrently
            # -------------------------------
            tools_to_call = [
                {"name": "add_numbers", "arguments": {"a": 10, "b": 5}},
                {"name": "hello", "arguments": {"a": "Ijaz"}},  # your hello tool
            ]

            # Call all tools concurrently using asyncio.gather
            results = await asyncio.gather(
                *[call_tool(session, tool["name"], tool["arguments"]) for tool in tools_to_call]
            )

            # -------------------------------
            # Print raw MCP tool results
            # -------------------------------
            print("\nTool results:")
            for name, value in results:
                print(f"Tool {name} returned:", value)

            # -------------------------------
            # Optional: short LLM summary via Azure OpenAI
            # -------------------------------
            summary = ", ".join(f"{name}={value}" for name, value in results)
            llm_resp = client.chat.completions.create(
                model=os.getenv("AZURE_OPENAI_DEPLOYMENT"),  # your deployed model name
                messages=[{
                    "role": "user",
                    "content": f"Summarize these tool results briefly: {summary}. Reply in one short line."
                }]
            )

            print("\nLLM says:", llm_resp.choices[0].message.content)

# -------------------------------
# Run main async function
# -------------------------------
if __name__ == "__main__":
    asyncio.run(main())
