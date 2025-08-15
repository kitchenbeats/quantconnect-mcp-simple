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
COPY sse_server.py .

# Install additional SSE transport dependencies not in pyproject.toml
RUN uv pip install starlette uvicorn

# Run the MCP server with SSE transport using uv environment
CMD ["uv", "run", "python", "sse_server.py"]
