# mcp_server.py
from mcp.server.fastmcp import FastMCP

mcp = FastMCP(name="math_server")

# each tool / API must be decorated with @mcp.tool() - ijaz
@mcp.tool()
def add_numbers(a: float, b: float) -> float:
    """Add two numbers"""
    return a + b

# each tool / API must be decorated with @mcp.tool() - ijaz
@mcp.tool()
def hello(a: str) -> str:
    return f"Hello {a} from MCP server!"

if __name__ == "__main__":
    # Run over stdio so clients can connect via subprocess
    mcp.run(transport="stdio")
