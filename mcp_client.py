# mcp_client_short_llm.py
import asyncio
import os
from dotenv import load_dotenv

from openai import AzureOpenAI
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

load_dotenv()

# Azure OpenAI client
client = AzureOpenAI(
    api_key=os.getenv("AZURE_OPENAI_API_KEY"),
    azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
    api_version=os.getenv("AZURE_OPENAI_API_VERSION"),
)


async def main():
    # MCP server configuration
    server_params = StdioServerParameters(
        command="python",
        args=["mcp_server.py"],  # your MCP server file
    )

    # Connect to MCP server
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            # List tools
            resp = await session.list_tools()
            print("Available tools/APIs:")
            for tool in resp.tools:
                name = getattr(tool, "name", None) or tool.get("name")
                desc = getattr(tool, "description", None) or tool.get("description")
                if not desc:
                    desc = "No metadata provided"
                print(f" - {name}: {desc}")

            # Call a tool
            result = await session.call_tool(
                name="add_numbers",
                arguments={"a": 10, "b": 5},
            )

            # Extract numeric result
            value = None
            if hasattr(result, "structuredContent") and isinstance(result.structuredContent, dict):
                value = result.structuredContent.get("result")
            elif hasattr(result, "content") and result.content:
                try:
                    value = float(result.content[0].text)
                except Exception:
                    value = result.content[0].text

            # Print raw API/tool result
            print("Tool/API response:", value)

            # ✅ Optional short LLM summary
            llm_resp = client.chat.completions.create(
                model=os.getenv("AZURE_OPENAI_DEPLOYMENT"),
                messages=[
                    {
                        "role": "user",
                        "content": f"The sum from the tool is {value}. Reply with just the number or a single short line."
                    }
                ],
            )

            print("LLM says:", llm_resp.choices[0].message.content)


if __name__ == "__main__":
    asyncio.run(main())
