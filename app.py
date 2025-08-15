"""
QuantConnect MCP Server with HTTP transport
Using FastMCP for proper protocol handling
"""

import os
from fastmcp import FastMCP
from fastmcp.server import HTTPServer
import httpx
from datetime import datetime

# Initialize FastMCP
mcp = FastMCP("quantconnect-mcp", dependencies=["httpx"])

# QuantConnect API configuration
QUANTCONNECT_USER_ID = os.getenv("QUANTCONNECT_USER_ID")
QUANTCONNECT_TOKEN = os.getenv("QUANTCONNECT_API_TOKEN")
QUANTCONNECT_BASE_URL = "https://www.quantconnect.com/api/v2"

async def qc_request(method: str, endpoint: str, data: dict = None):
    """Make authenticated request to QuantConnect API"""
    headers = {
        "Authorization": f"Bearer {QUANTCONNECT_USER_ID}:{QUANTCONNECT_TOKEN}",
        "Content-Type": "application/json"
    }
    
    async with httpx.AsyncClient() as client:
        url = f"{QUANTCONNECT_BASE_URL}{endpoint}"
        
        if method == "GET":
            response = await client.get(url, headers=headers)
        elif method == "POST":
            response = await client.post(url, headers=headers, json=data or {})
        else:
            raise ValueError(f"Unsupported method: {method}")
        
        if response.status_code == 200:
            return response.json()
        else:
            return {"error": f"API error: {response.status_code}", "details": response.text}

@mcp.tool()
async def list_projects() -> dict:
    """List all QuantConnect projects"""
    result = await qc_request("GET", "/projects/read")
    return {"projects": result.get("projects", [])}

@mcp.tool()
async def read_project(project_id: int) -> dict:
    """Read a specific QuantConnect project by ID"""
    result = await qc_request("GET", f"/projects/read/{project_id}")
    return result

@mcp.tool()
async def create_project(name: str, language: str = "Python") -> dict:
    """Create a new QuantConnect project"""
    data = {"name": name, "language": language}
    result = await qc_request("POST", "/projects/create", data)
    return result

@mcp.tool()
async def update_file(project_id: int, file_name: str, content: str) -> dict:
    """Update a file in a QuantConnect project"""
    data = {
        "projectId": project_id,
        "name": file_name,
        "content": content
    }
    result = await qc_request("POST", "/files/update", data)
    return result

@mcp.tool()
async def create_backtest(project_id: int, name: str = None) -> dict:
    """Create and run a backtest for a project"""
    data = {
        "projectId": project_id,
        "backtestName": name or f"Backtest {datetime.now().isoformat()}"
    }
    result = await qc_request("POST", "/backtests/create", data)
    return result

@mcp.tool()
async def read_backtest(project_id: int, backtest_id: str) -> dict:
    """Read backtest results"""
    result = await qc_request("GET", f"/backtests/read?projectId={project_id}&backtestId={backtest_id}")
    return result

@mcp.tool()
async def get_account() -> dict:
    """Get QuantConnect account information"""
    result = await qc_request("GET", "/account/read")
    return result

@mcp.tool()
async def compile_project(project_id: int) -> dict:
    """Compile a QuantConnect project to check for errors"""
    data = {"projectId": project_id}
    result = await qc_request("POST", "/compile/create", data)
    return result

@mcp.tool()
async def deploy_live(
    project_id: int,
    node_id: str,
    brokerage: str = "QuantConnectBrokerage",
    base_currency: str = "USD"
) -> dict:
    """Deploy a project to live trading"""
    data = {
        "projectId": project_id,
        "nodeId": node_id,
        "brokerage": brokerage,
        "baseCurrency": base_currency
    }
    result = await qc_request("POST", "/live/create", data)
    return result

@mcp.tool()
async def stop_live(project_id: int) -> dict:
    """Stop a live trading algorithm"""
    result = await qc_request("POST", f"/live/update/stop?projectId={project_id}")
    return result

@mcp.tool()
async def health_check() -> dict:
    """Check if QuantConnect API is accessible"""
    try:
        if not QUANTCONNECT_USER_ID or not QUANTCONNECT_TOKEN:
            return {
                "status": "unhealthy",
                "error": "Missing credentials",
                "user_id_set": bool(QUANTCONNECT_USER_ID),
                "token_set": bool(QUANTCONNECT_TOKEN)
            }
        
        account = await get_account()
        return {
            "status": "healthy",
            "user_id": QUANTCONNECT_USER_ID,
            "organization_id": account.get("organizationId"),
            "credit": account.get("credit")
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e),
            "user_id": QUANTCONNECT_USER_ID
        }

# Create HTTP server
app = HTTPServer(mcp).create_app()

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8080))
    uvicorn.run(app, host="0.0.0.0", port=port)