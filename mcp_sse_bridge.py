#!/usr/bin/env python3
"""
MCP SSE Bridge for QuantConnect
Properly implements MCP-over-SSE protocol for Claude
"""

import os
import sys
import json
import asyncio
import subprocess
from typing import AsyncGenerator, Optional
from fastapi import FastAPI, Request, Response, HTTPException
from fastapi.responses import StreamingResponse
from sse_starlette.sse import EventSourceResponse
import uvicorn
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI()

# Store active MCP processes
mcp_processes = {}

@app.get("/health")
async def health():
    return {"status": "ok"}

@app.get("/")
async def root():
    return {
        "mcp": {
            "version": "1.0.0", 
            "name": "quantconnect-mcp",
            "description": "QuantConnect MCP Server"
        }
    }

class MCPSession:
    def __init__(self, session_id: str):
        self.session_id = session_id
        self.process = None
        self.stdin = None
        self.stdout = None
        
    async def start(self):
        """Start the MCP server subprocess"""
        logger.info(f"Starting MCP session {self.session_id}")
        
        # Set environment variables
        env = os.environ.copy()
        env["QUANTCONNECT_USER_ID"] = os.getenv("QUANTCONNECT_USER_ID", "")
        env["QUANTCONNECT_TOKEN"] = os.getenv("QUANTCONNECT_TOKEN", "")
        env["QUANTCONNECT_ORGANIZATION_ID"] = os.getenv("QUANTCONNECT_ORGANIZATION_ID", "")
        
        # Start MCP server with stdio transport
        self.process = await asyncio.create_subprocess_exec(
            "uv", "run", "src/main.py",
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd="/app",
            env=env
        )
        
        self.stdin = self.process.stdin
        self.stdout = self.process.stdout
        
    async def send_message(self, message: dict):
        """Send a message to the MCP server"""
        if not self.stdin:
            raise Exception("Session not started")
            
        message_str = json.dumps(message) + "\n"
        self.stdin.write(message_str.encode())
        await self.stdin.drain()
        
    async def read_messages(self):
        """Read messages from the MCP server"""
        if not self.stdout:
            raise Exception("Session not started")
            
        while True:
            line = await self.stdout.readline()
            if not line:
                break
                
            try:
                # Parse JSON message from MCP server
                message = json.loads(line.decode().strip())
                yield message
            except json.JSONDecodeError:
                # Skip non-JSON lines (like debug output)
                continue
                
    async def close(self):
        """Close the MCP session"""
        if self.process:
            self.process.terminate()
            await self.process.wait()

async def handle_sse(request: Request) -> AsyncGenerator:
    """Handle SSE connection for MCP"""
    session_id = request.headers.get("x-session-id", "default")
    session = MCPSession(session_id)
    
    try:
        # Start the MCP session
        await session.start()
        mcp_processes[session_id] = session
        
        # Send initial connection message
        yield {
            "event": "message",
            "data": json.dumps({
                "jsonrpc": "2.0",
                "method": "connection.ready"
            })
        }
        
        # Read messages from MCP server and forward via SSE
        async for message in session.read_messages():
            yield {
                "event": "message", 
                "data": json.dumps(message)
            }
            
    except Exception as e:
        logger.error(f"SSE error: {e}")
        yield {
            "event": "error",
            "data": json.dumps({"error": str(e)})
        }
    finally:
        await session.close()
        if session_id in mcp_processes:
            del mcp_processes[session_id]

@app.get("/sse")
async def sse_endpoint(request: Request):
    """SSE endpoint for MCP protocol"""
    return EventSourceResponse(handle_sse(request))

@app.post("/messages")
async def messages_endpoint(request: Request):
    """Receive messages from client and forward to MCP server"""
    session_id = request.headers.get("x-session-id", "default")
    
    if session_id not in mcp_processes:
        raise HTTPException(status_code=400, detail="Session not found")
        
    session = mcp_processes[session_id]
    message = await request.json()
    
    try:
        await session.send_message(message)
        return {"status": "ok"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    port = int(os.getenv("PORT", 8080))
    uvicorn.run(app, host="0.0.0.0", port=port)