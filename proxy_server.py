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
user_id = os.getenv("QUANTCONNECT_USER_ID", "")
api_token = os.getenv("QUANTCONNECT_API_TOKEN", "")
org_id = os.getenv("QUANTCONNECT_ORGANIZATION_ID", "")

print(f"🔐 QuantConnect Credentials Debug:")
print(f"   User ID: {'✅ SET' if user_id else '❌ MISSING'} ({user_id[:10]}...)" if user_id else "   User ID: ❌ MISSING")
print(f"   API Token: {'✅ SET' if api_token else '❌ MISSING'} ({'*' * len(api_token[:10]) + '...' if api_token else 'NONE'})")
print(f"   Organization ID: {'✅ SET' if org_id else '❌ MISSING'} ({org_id[:10]}...)" if org_id else "   Organization ID: ❌ MISSING")

os.environ["QUANTCONNECT_USER_ID"] = user_id
os.environ["QUANTCONNECT_API_TOKEN"] = api_token
os.environ["QUANTCONNECT_ORGANIZATION_ID"] = org_id

# Create a proxy server that runs the main MCP server
# This provides session isolation and transport bridging
proxy = FastMCP.as_proxy(
    ProxyClient("src/main.py")  # Path to the backend server script
)

# Export the ASGI app for deployment
app = proxy.http_app()

# Add a simple health check endpoint to verify credentials
from fastapi import FastAPI
from fastapi.responses import JSONResponse

# Create a FastAPI wrapper to add health check
fastapi_app = FastAPI()

# Mount the MCP app
fastapi_app.mount("/mcp", app)

@fastapi_app.get("/health")
async def health_check():
    """Health check endpoint to verify credential loading and QuantConnect API"""
    import sys
    sys.path.append('/app/src')
    
    user_id = os.getenv("QUANTCONNECT_USER_ID", "")
    api_token = os.getenv("QUANTCONNECT_API_TOKEN", "")
    org_id = os.getenv("QUANTCONNECT_ORGANIZATION_ID", "")
    
    result = {
        "status": "ok",
        "credentials": {
            "user_id": "SET" if user_id else "MISSING",
            "api_token": "SET" if api_token else "MISSING", 
            "organization_id": "SET" if org_id else "MISSING"
        },
        "user_id_preview": user_id[:6] + "..." if user_id else None,
        "api_token_preview": api_token[:8] + "..." if api_token else None
    }
    
    # Test actual QuantConnect API if credentials are present
    if user_id and api_token:
        try:
            from api_connection import post
            # Try to read account info
            account_response = await post('/account/read')
            result["quantconnect_api"] = {
                "status": "SUCCESS",
                "account_found": True,
                "organization": account_response.get("organization", {}).get("id", "unknown") if account_response else "no_data"
            }
        except Exception as e:
            result["quantconnect_api"] = {
                "status": "FAILED", 
                "error": str(e),
                "error_type": type(e).__name__
            }
    else:
        result["quantconnect_api"] = {
            "status": "SKIPPED",
            "reason": "Missing credentials"
        }
    
    return result

# Override app export
app = fastapi_app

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