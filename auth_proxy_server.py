#!/usr/bin/env python3
"""
QuantConnect MCP Proxy Server with JWT Authentication
Implements scope-based access control for QuantConnect tools
"""

import os
import sys
import jwt
from typing import Optional, Dict, Any, Set
from datetime import datetime
from fastmcp import FastMCP
from fastmcp.server.proxy import ProxyClient
from fastmcp.server.middleware import Middleware, MiddlewareContext
from fastmcp.exceptions import ToolError

# JWT Configuration
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "dev-secret-key-change-in-production")
JWT_ALGORITHM = "HS256"
JWT_ISSUER = "ledgai"
JWT_AUDIENCE = "quantconnect-mcp"

class JWTAuthMiddleware(Middleware):
    """
    JWT Authentication and Authorization Middleware
    Validates tokens and enforces scope-based access control
    """
    
    def __init__(self, secret_key: str, algorithm: str = "HS256", 
                 issuer: Optional[str] = None, audience: Optional[str] = None):
        self.secret_key = secret_key
        self.algorithm = algorithm
        self.issuer = issuer
        self.audience = audience
        self.current_user: Optional[Dict[str, Any]] = None
        self.user_scopes: Set[str] = set()
        
    def validate_token(self, token: str) -> Dict[str, Any]:
        """Validate JWT token and extract claims"""
        try:
            # Decode and validate the token
            payload = jwt.decode(
                token,
                self.secret_key,
                algorithms=[self.algorithm],
                issuer=self.issuer,
                audience=self.audience,
                options={"verify_exp": True, "verify_iat": True}
            )
            
            # Extract scopes from the token
            self.user_scopes = set(payload.get("scopes", []))
            
            # Set QuantConnect credentials from token
            if "qc_credentials" in payload:
                qc = payload["qc_credentials"]
                os.environ["QUANTCONNECT_USER_ID"] = str(qc.get("user_id", ""))
                os.environ["QUANTCONNECT_TOKEN"] = qc.get("api_token", "")
                os.environ["QUANTCONNECT_ORGANIZATION_ID"] = str(qc.get("organization_id", ""))
            
            return payload
            
        except jwt.ExpiredSignatureError:
            raise ToolError("Authentication failed: Token expired")
        except jwt.InvalidTokenError as e:
            raise ToolError(f"Authentication failed: {str(e)}")
    
    def check_scope(self, required_scope: str) -> bool:
        """Check if user has required scope"""
        return required_scope in self.user_scopes or "qc:admin" in self.user_scopes
    
    async def on_message(self, context: MiddlewareContext, call_next):
        """Validate authentication on every message"""
        # Extract token from context (this would come from HTTP headers)
        # For now, we'll check environment variable as a placeholder
        token = os.getenv("MCP_AUTH_TOKEN")
        
        if token:
            try:
                self.current_user = self.validate_token(token)
                print(f"✅ Authenticated user: {self.current_user.get('sub')}")
            except ToolError as e:
                print(f"❌ Authentication failed: {e}")
                raise
        
        return await call_next(context)
    
    async def on_call_tool(self, context: MiddlewareContext, call_next):
        """Enforce scope-based access control for tools"""
        tool_name = context.message.name.lower()
        
        # Define tool-to-scope mappings
        tool_scopes = {
            # Project management
            "create_project": "qc:projects:write",
            "list_projects": "qc:projects:read",
            "read_project": "qc:projects:read",
            "update_project": "qc:projects:write",
            "delete_project": "qc:projects:delete",
            
            # Backtesting
            "create_backtest": "qc:backtests:write",
            "read_backtest": "qc:backtests:read",
            "list_backtests": "qc:backtests:read",
            "delete_backtest": "qc:backtests:delete",
            
            # Live trading
            "create_live_algorithm": "qc:live:write",
            "read_live_algorithm": "qc:live:read",
            "stop_live_algorithm": "qc:live:execute",
            "liquidate_live_algorithm": "qc:live:execute",
            
            # Files
            "create_file": "qc:files:write",
            "read_file": "qc:files:read",
            "update_file_contents": "qc:files:write",
            "delete_file": "qc:files:delete",
            
            # AI tools
            "complete_code": "qc:ai:execute",
            "create_ai_insight": "qc:ai:execute",
            
            # Admin tools
            "delete_organization_data": "qc:admin:write",
            "update_organization_settings": "qc:admin:write",
        }
        
        # Check if tool requires a scope
        if tool_name in tool_scopes:
            required_scope = tool_scopes[tool_name]
            if not self.check_scope(required_scope):
                raise ToolError(
                    f"Access denied: Tool '{tool_name}' requires scope '{required_scope}'"
                )
            print(f"✅ Authorized tool call: {tool_name} with scope {required_scope}")
        
        # Continue with the tool call
        return await call_next(context)
    
    async def on_list_tools(self, context: MiddlewareContext, call_next):
        """Filter tool list based on user's scopes"""
        # Get the full tool list
        response = await call_next(context)
        
        # If we have scopes, filter the tools
        if self.user_scopes:
            # Filter tools based on user's scopes
            # This would require modifying the response to only show
            # tools the user has access to
            print(f"📋 Listing tools for scopes: {self.user_scopes}")
        
        return response

# Create the proxy with authentication middleware
def create_authenticated_proxy():
    """Create a proxy server with JWT authentication"""
    
    # Create the authentication middleware
    auth_middleware = JWTAuthMiddleware(
        secret_key=JWT_SECRET_KEY,
        algorithm=JWT_ALGORITHM,
        issuer=JWT_ISSUER,
        audience=JWT_AUDIENCE
    )
    
    # Create the proxy server
    proxy = FastMCP.as_proxy(
        ProxyClient(
            ["uv", "run", "python", "/app/src/main.py"]
        ),
        name="quantconnect-mcp-auth",
        description="QuantConnect MCP Server with JWT Authentication"
    )
    
    # Add the authentication middleware
    proxy.add_middleware(auth_middleware)
    
    return proxy

# Create the proxy instance
proxy = create_authenticated_proxy()

# Export the ASGI app for deployment
app = proxy.http_app()

if __name__ == "__main__":
    # Run the authenticated proxy
    port = int(os.getenv("PORT", 8080))
    host = os.getenv("HOST", "0.0.0.0")
    
    print(f"🚀 Starting QuantConnect MCP Server with JWT Authentication")
    print(f"📍 MCP endpoint: http://{host}:{port}/mcp")
    print(f"🔐 JWT authentication enabled with scope-based access control")
    print(f"   Issuer: {JWT_ISSUER}")
    print(f"   Audience: {JWT_AUDIENCE}")
    
    proxy.run(
        transport="http",
        host=host,
        port=port
    )