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
COPY proxy_server.py .

# Install FastMCP and dependencies
RUN uv pip install fastmcp starlette uvicorn

# Run the proxy server that bridges stdio to HTTP
CMD ["uv", "run", "python", "proxy_server.py"]
