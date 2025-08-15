import os
import json
import httpx
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Any, Dict, Optional, List
import logging
from datetime import datetime
import asyncio

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="QuantConnect MCP HTTP Proxy")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class MCPRequest(BaseModel):
    jsonrpc: str = "2.0"
    method: str
    params: Optional[Dict[str, Any]] = None
    id: Optional[Any] = None

class MCPResponse(BaseModel):
    jsonrpc: str = "2.0"
    result: Optional[Any] = None
    error: Optional[Dict[str, Any]] = None
    id: Optional[Any] = None

# QuantConnect API client
class QuantConnectClient:
    def __init__(self):
        self.user_id = os.getenv("QUANTCONNECT_USER_ID")
        self.token = os.getenv("QUANTCONNECT_API_TOKEN")
        self.base_url = "https://www.quantconnect.com/api/v2"
        self.headers = {
            "Authorization": f"Bearer {self.user_id}:{self.token}",
            "Content-Type": "application/json"
        }
    
    async def make_request(self, method: str, endpoint: str, data: Optional[Dict] = None):
        """Make a request to QuantConnect API"""
        async with httpx.AsyncClient() as client:
            url = f"{self.base_url}{endpoint}"
            if method == "GET":
                response = await client.get(url, headers=self.headers, params=data)
            elif method == "POST":
                response = await client.post(url, headers=self.headers, json=data)
            elif method == "DELETE":
                response = await client.delete(url, headers=self.headers)
            else:
                raise ValueError(f"Unsupported method: {method}")
            
            if response.status_code != 200:
                raise HTTPException(status_code=response.status_code, detail=response.text)
            
            return response.json()

# Initialize QuantConnect client
qc_client = QuantConnectClient()

async def handle_mcp_request(request: Dict[str, Any]) -> Dict[str, Any]:
    """Handle MCP protocol requests"""
    method = request.get("method")
    params = request.get("params", {})
    request_id = request.get("id")
    
    try:
        # Handle MCP protocol initialization
        if method == "initialize":
            return {
                "jsonrpc": "2.0",
                "result": {
                    "protocolVersion": "2025-04-04",
                    "capabilities": {
                        "tools": {},
                        "prompts": {}
                    },
                    "serverInfo": {
                        "name": "quantconnect-mcp",
                        "version": "1.0.0"
                    }
                },
                "id": request_id
            }
        
        # Handle different MCP methods
        elif method == "tools/list":
            # Return available tools in MCP format
            result = {
                "tools": [
                    {
                        "name": "list_projects",
                        "description": "List all QuantConnect projects",
                        "inputSchema": {
                            "type": "object",
                            "properties": {}
                        }
                    },
                    {
                        "name": "read_project", 
                        "description": "Read QuantConnect project details",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "projectId": {
                                    "type": "integer",
                                    "description": "The project ID"
                                }
                            },
                            "required": ["projectId"]
                        }
                    },
                    {
                        "name": "create_backtest",
                        "description": "Create a backtest for a project",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "projectId": {
                                    "type": "integer",
                                    "description": "The project ID"
                                },
                                "name": {
                                    "type": "string",
                                    "description": "Name for the backtest"
                                }
                            },
                            "required": ["projectId"]
                        }
                    },
                    {
                        "name": "get_account",
                        "description": "Get QuantConnect account information",
                        "inputSchema": {
                            "type": "object",
                            "properties": {}
                        }
                    }
                ]
            }
        
        elif method == "tools/call":
            # Handle tool calls
            tool_name = params.get("name")
            tool_args = params.get("arguments", {})
            
            if tool_name == "list_projects":
                # List projects from QuantConnect
                response = await qc_client.make_request("GET", "/projects/read")
                result = {"projects": response.get("projects", [])}
        
            elif tool_name == "read_project":
                # Read specific project
                project_id = tool_args.get("projectId")
                if not project_id:
                    raise ValueError("projectId is required")
                response = await qc_client.make_request("GET", f"/projects/read/{project_id}")
                result = response
            
            elif tool_name == "get_account":
                # Get account information
                response = await qc_client.make_request("GET", "/account/read")
                result = response
            
            elif tool_name == "create_backtest":
                # Create a backtest
                project_id = tool_args.get("projectId")
                if not project_id:
                    raise ValueError("projectId is required")
                
                backtest_name = tool_args.get("name", f"Backtest {datetime.now().isoformat()}")
                response = await qc_client.make_request("POST", f"/backtests/create", {
                    "projectId": project_id,
                    "name": backtest_name
                })
                result = response
            
            else:
                return {
                    "jsonrpc": "2.0",
                    "error": {
                        "code": -32601,
                        "message": f"Unknown tool: {tool_name}"
                    },
                    "id": request_id
                }
        
        else:
            # Unsupported method
            return {
                "jsonrpc": "2.0",
                "error": {
                    "code": -32601,
                    "message": f"Method not found: {method}"
                },
                "id": request_id
            }
        
        return {
            "jsonrpc": "2.0",
            "result": result,
            "id": request_id
        }
        
    except Exception as e:
        logger.error(f"Error handling MCP request: {e}")
        return {
            "jsonrpc": "2.0",
            "error": {
                "code": -32603,
                "message": "Internal error",
                "data": str(e)
            },
            "id": request_id
        }

@app.get("/health")
async def health_check():
    """Health check endpoint with actual QuantConnect API test"""
    try:
        # Test the actual QuantConnect API connection
        response = await qc_client.make_request("GET", "/account/read")
        
        return {
            "status": "healthy",
            "message": "Connected to QuantConnect API successfully",
            "environment": {
                "user_id": os.getenv("QUANTCONNECT_USER_ID", "not set"),
                "has_token": bool(os.getenv("QUANTCONNECT_API_TOKEN")),
            },
            "account": {
                "organizationId": response.get("organizationId"),
                "credit": response.get("credit")
            }
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "message": "Failed to connect to QuantConnect API",
            "error": str(e),
            "environment": {
                "user_id": os.getenv("QUANTCONNECT_USER_ID", "not set"),
                "has_token": bool(os.getenv("QUANTCONNECT_API_TOKEN")),
            }
        }

@app.post("/mcp")
async def mcp_proxy(request: Request):
    """Handle MCP protocol requests with SSE streaming support"""
    try:
        # Parse the raw request body
        body = await request.json()
        
        # Handle the MCP request
        result = await handle_mcp_request(body)
        
        # Return JSON response
        return result
        
    except Exception as e:
        logger.error(f"MCP proxy error: {e}")
        return {
            "jsonrpc": "2.0",
            "error": {
                "code": -32603,
                "message": "Internal error",
                "data": str(e)
            },
            "id": body.get("id") if "body" in locals() else None
        }

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "service": "QuantConnect MCP HTTP Proxy",
        "version": "1.0.0",
        "endpoints": {
            "/health": "Health check with QuantConnect API test",
            "/mcp": "MCP protocol proxy (POST)",
            "/docs": "API documentation"
        }
    }

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8080))
    uvicorn.run(app, host="0.0.0.0", port=port)