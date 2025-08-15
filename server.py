#!/usr/bin/env python3
"""
QuantConnect MCP Server - Production Ready
Using FastMCP 2.11.0+ with best practices for remote deployment
"""

import os
import sys
from fastmcp import FastMCP

# Set the path to ensure we can import properly
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'src'))

# Import tool registration functions
from tools.account import register_account_tools
from tools.project import register_project_tools
from tools.project_collaboration import register_project_collaboration_tools
from tools.project_nodes import register_project_node_tools
from tools.compile import register_compile_tools
from tools.files import register_file_tools
from tools.backtests import register_backtest_tools
from tools.optimizations import register_optimization_tools
from tools.live import register_live_trading_tools
from tools.live_commands import register_live_trading_command_tools
from tools.object_store import register_object_store_tools
from tools.lean_versions import register_lean_version_tools
from tools.ai import register_ai_tools
from tools.mcp_server_version import register_mcp_server_version_tools

# Initialize the FastMCP server
mcp = FastMCP(
    "quantconnect-mcp",
    description="QuantConnect algorithmic trading MCP server with 60+ tools"
)

# Set QuantConnect credentials from environment
@mcp.startup
async def setup_credentials():
    """Initialize QuantConnect credentials on server startup"""
    os.environ["QUANTCONNECT_USER_ID"] = os.getenv("QUANTCONNECT_USER_ID", "")
    os.environ["QUANTCONNECT_TOKEN"] = os.getenv("QUANTCONNECT_TOKEN", "")
    os.environ["QUANTCONNECT_ORGANIZATION_ID"] = os.getenv("QUANTCONNECT_ORGANIZATION_ID", "")
    print(f"✅ QuantConnect MCP Server initialized")
    print(f"   User ID: {os.getenv('QUANTCONNECT_USER_ID', 'Not set')}")

# Register all the tools
registration_functions = [
    register_account_tools,
    register_project_tools,
    register_project_collaboration_tools,
    register_project_node_tools,
    register_compile_tools,
    register_file_tools,
    register_backtest_tools,
    register_optimization_tools,
    register_live_trading_tools,
    register_live_trading_command_tools,
    register_object_store_tools,
    register_lean_version_tools,
    register_ai_tools,
    register_mcp_server_version_tools,
]

for f in registration_functions:
    f(mcp)

# Export the ASGI app for deployment
app = mcp.http_app()

if __name__ == "__main__":
    # For direct execution, run with HTTP transport
    # In production, use the ASGI app with uvicorn
    port = int(os.getenv("PORT", 8080))
    host = os.getenv("HOST", "0.0.0.0")
    
    print(f"🚀 Starting QuantConnect MCP Server on {host}:{port}")
    print(f"📍 MCP endpoint will be available at http://{host}:{port}/mcp")
    
    # Run with HTTP transport for production
    mcp.run(
        transport="http",
        host=host,
        port=port
    )