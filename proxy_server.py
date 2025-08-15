#!/usr/bin/env python3
"""
QuantConnect MCP Proxy Server
Proxies the stdio-based MCP server over HTTP for remote access
Following FastMCP best practices for production deployment
"""

import os
import sys
from fastmcp import FastMCP
from fastmcp.server.proxy import ProxyClient

# Set environment variables for QuantConnect
os.environ["QUANTCONNECT_USER_ID"] = os.getenv("QUANTCONNECT_USER_ID", "")
os.environ["QUANTCONNECT_TOKEN"] = os.getenv("QUANTCONNECT_TOKEN", "")
os.environ["QUANTCONNECT_ORGANIZATION_ID"] = os.getenv("QUANTCONNECT_ORGANIZATION_ID", "")

# Create a proxy server that runs the main MCP server
# This provides session isolation and transport bridging
proxy = FastMCP.as_proxy(
    ProxyClient(
        # Command to run the original MCP server with stdio transport
        ["uv", "run", "python", "src/main.py"],
        cwd="/app"
    ),
    name="quantconnect-mcp-proxy",
    description="QuantConnect MCP Server - HTTP Proxy for remote access"
)

# Export the ASGI app for deployment
app = proxy.http_app()

if __name__ == "__main__":
    # Run the proxy with HTTP transport
    port = int(os.getenv("PORT", 8080))
    host = os.getenv("HOST", "0.0.0.0")
    
    print(f"🚀 Starting QuantConnect MCP Proxy Server on {host}:{port}")
    print(f"📍 MCP endpoint available at http://{host}:{port}/mcp")
    print(f"✅ Proxying to stdio MCP server with session isolation")
    
    proxy.run(
        transport="http",
        host=host,
        port=port
    )