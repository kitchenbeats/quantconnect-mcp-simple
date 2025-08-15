#!/usr/bin/env python3
"""
SSE Server for QuantConnect MCP
Bridges stdio MCP server to SSE for remote access
"""

import os
import sys
import json
import asyncio
import subprocess
from typing import AsyncGenerator
from fastapi import FastAPI, Request, Response
from fastapi.responses import StreamingResponse
from sse_starlette.sse import EventSourceResponse
import uvicorn

app = FastAPI()

# Set environment variables for QuantConnect
os.environ["QUANTCONNECT_USER_ID"] = os.getenv("QUANTCONNECT_USER_ID", "")
os.environ["QUANTCONNECT_TOKEN"] = os.getenv("QUANTCONNECT_TOKEN", "")
os.environ["QUANTCONNECT_ORGANIZATION_ID"] = os.getenv("QUANTCONNECT_ORGANIZATION_ID", "")

@app.get("/health")
async def health():
    return {"status": "ok"}

@app.get("/")
async def root():
    return {
        "mcp": {
            "version": "1.0.0",
            "name": "quantconnect-mcp",
            "description": "QuantConnect MCP Server with SSE transport"
        }
    }

async def handle_sse(request: Request) -> AsyncGenerator:
    """Bridge stdio MCP server to SSE"""
    
    # Start the MCP server as a subprocess
    process = await asyncio.create_subprocess_exec(
        sys.executable, "src/main.py",
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        cwd="/app"
    )
    
    # Stream output from MCP server to SSE
    while True:
        if process.stdout:
            line = await process.stdout.readline()
            if line:
                yield {
                    "event": "message",
                    "data": line.decode().strip()
                }
            else:
                break
        await asyncio.sleep(0.01)

@app.get("/sse")
async def sse_endpoint(request: Request):
    """SSE endpoint for MCP communication"""
    return EventSourceResponse(handle_sse(request))

@app.post("/messages")
async def messages_endpoint(request: Request):
    """Receive messages from client and forward to MCP server"""
    # This would handle incoming messages from Claude
    # and forward them to the stdio MCP server
    body = await request.json()
    return {"status": "ok"}

if __name__ == "__main__":
    port = int(os.getenv("PORT", 8080))
    uvicorn.run(app, host="0.0.0.0", port=port)