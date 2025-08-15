# Use a slim Python base image
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install uv
RUN pip install uv

# Copy dependency files
COPY pyproject.toml .

# Generate uv.lock during the build
RUN uv lock

# Install dependencies with uv
RUN uv sync --frozen

# Copy source code
COPY src/ src/
COPY mcp_sse_bridge.py .

# Install FastAPI and SSE support for the bridge
RUN pip install fastapi uvicorn sse-starlette

# Run the MCP SSE bridge
CMD ["python", "mcp_sse_bridge.py"]
