from fastmcp.server import create_proxy

# Proxy to the remote FastMCP Cloud server (Streamable HTTP, /mcp URL).
mcp = create_proxy(
    "https://beneficial-turquoise-grasshopper.fastmcp.app/mcp",
    name="Test Server Proxy",
)

if __name__ == "__main__":
    # Runs over STDIO, which Claude Desktop can launch as a local server.
    mcp.run()
