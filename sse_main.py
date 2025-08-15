#!/usr/bin/env python3
"""
QuantConnect MCP Server with SSE Transport
Uses the official MCP SDK's SSE transport
"""

import os
import sys
from mcp.server import Server
from mcp.server.sse import SseServerTransport
from starlette.applications import Starlette
from starlette.routing import Route
import uvicorn

# Add src to path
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

# Create MCP server
mcp = Server("quantconnect-mcp")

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

# Create SSE transport
sse = SseServerTransport("/sse", "/messages")

# Create Starlette app with SSE endpoints
async def health(request):
    return {"status": "ok"}

async def root(request):
    return {
        "mcp": {
            "version": "1.0.0",
            "name": "quantconnect-mcp",
            "description": "QuantConnect MCP Server with SSE transport"
        }
    }

# Mount SSE app
app = Starlette(
    routes=[
        Route("/", root),
        Route("/health", health),
    ]
)

# Add SSE routes to the app
app.mount("/", sse.get_asgi_app(mcp))

if __name__ == "__main__":
    port = int(os.getenv("PORT", 8080))
    uvicorn.run(app, host="0.0.0.0", port=port)