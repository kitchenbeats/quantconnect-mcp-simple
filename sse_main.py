#!/usr/bin/env python3
"""
QuantConnect MCP Server with SSE Transport
Simply runs the main FastMCP server with SSE transport
"""

import os
import sys

# Set the path to ensure we can import properly
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'src'))

# Import the already configured MCP server from main.py
from main import mcp

if __name__ == "__main__":
    # Run with SSE transport on the configured port
    port = int(os.getenv("PORT", 8080))
    mcp.run(transport="sse", port=port)