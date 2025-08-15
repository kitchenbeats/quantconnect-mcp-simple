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
COPY sse_main.py .

# Install MCP SDK with SSE support
RUN pip install mcp starlette uvicorn

# Run the MCP server with SSE transport
CMD ["python", "sse_main.py"]
