#!/usr/bin/env python3
"""
QuantConnect MCP Server with HTTP Transport
Uses modern HTTP (Streamable HTTP) transport for better compatibility
"""

import os
import sys

# Set the path to ensure we can import properly
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'src'))

# Import the already configured MCP server from main.py
from main import mcp

if __name__ == "__main__":
    # Run with HTTP transport on the configured port
    # HTTP transport is recommended over SSE for new deployments
    port = int(os.getenv("PORT", 8080))
    mcp.run(transport="http", host="0.0.0.0", port=port)