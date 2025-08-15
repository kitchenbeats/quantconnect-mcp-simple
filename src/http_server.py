"""
Simple HTTP/SSE server for QuantConnect MCP
NO AUTHENTICATION - Just get it working!
"""

import os
import sys
import json
from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse, JSONResponse
from sse_starlette.sse import EventSourceResponse
import uvicorn
import asyncio
from typing import AsyncGenerator

# Add src to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Import the MCP server
from main import mcp

app = FastAPI()

@app.get("/")
async def root():
    """Health check and info"""
    return {
        "service": "quantconnect-mcp",
        "status": "running",
        "message": "QuantConnect MCP Server - No Auth Required",
        "endpoints": {
            "sse": "/mcp/sse",
            "health": "/health"
        }
    }

@app.get("/health")
async def health():
    """Health check for DigitalOcean"""
    return {"status": "ok"}

async def mcp_event_stream(request: Request) -> AsyncGenerator:
    """SSE stream for MCP protocol"""
    
    # Set QuantConnect credentials from environment
    os.environ["QUANTCONNECT_USER_ID"] = os.getenv("QUANTCONNECT_USER_ID", "")
    os.environ["QUANTCONNECT_TOKEN"] = os.getenv("QUANTCONNECT_TOKEN", "")
    os.environ["QUANTCONNECT_ORGANIZATION_ID"] = os.getenv("QUANTCONNECT_ORGANIZATION_ID", "")
    
    # Send initial ready message
    yield {
        "event": "ready",
        "data": json.dumps({
            "server": "quantconnect-mcp",
            "version": "1.0.0"
        })
    }
    
    # Keep connection alive
    while True:
        await asyncio.sleep(30)
        yield {
            "event": "ping",
            "data": json.dumps({"timestamp": os.time.time()})
        }

@app.get("/mcp/sse")
async def mcp_sse_endpoint(request: Request):
    """SSE endpoint for MCP protocol"""
    return EventSourceResponse(mcp_event_stream(request))

@app.post("/mcp")
async def mcp_post_endpoint(request: Request):
    """Simple POST endpoint for MCP commands"""
    
    # Set QuantConnect credentials
    os.environ["QUANTCONNECT_USER_ID"] = os.getenv("QUANTCONNECT_USER_ID", "")
    os.environ["QUANTCONNECT_TOKEN"] = os.getenv("QUANTCONNECT_TOKEN", "")
    os.environ["QUANTCONNECT_ORGANIZATION_ID"] = os.getenv("QUANTCONNECT_ORGANIZATION_ID", "")
    
    try:
        body = await request.json()
        
        # Simple routing for basic methods
        method = body.get("method", "")
        
        if method == "initialize":
            return JSONResponse({
                "jsonrpc": "2.0",
                "id": body.get("id"),
                "result": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {
                        "tools": {},
                        "prompts": None,
                        "resources": None
                    },
                    "serverInfo": {
                        "name": "quantconnect-mcp",
                        "version": "1.0.0"
                    }
                }
            })
        
        elif method == "tools/list":
            # Return simplified tool list
            return JSONResponse({
                "jsonrpc": "2.0",
                "id": body.get("id"),
                "result": {
                    "tools": [
                        {"name": "create_project", "description": "Create a QuantConnect project"},
                        {"name": "list_projects", "description": "List all projects"},
                        {"name": "create_backtest", "description": "Run a backtest"},
                        {"name": "read_backtest", "description": "Get backtest results"}
                    ]
                }
            })
        
        else:
            # For now, just acknowledge
            return JSONResponse({
                "jsonrpc": "2.0",
                "id": body.get("id"),
                "result": {"status": "ok", "method": method}
            })
            
    except Exception as e:
        return JSONResponse({
            "jsonrpc": "2.0",
            "error": {
                "code": -32603,
                "message": str(e)
            }
        }, status_code=500)

if __name__ == "__main__":
    port = int(os.getenv("PORT", 8080))
    uvicorn.run(app, host="0.0.0.0", port=port)