const express = require('express');
const { spawn } = require('child_process');
const cors = require('cors');

const app = express();
app.use(cors());
app.use(express.json({ limit: '50mb' }));

const PORT = process.env.PORT || 8080;

// Health check endpoint
app.get('/health', async (req, res) => {
  try {
    // Test if we can communicate with QuantConnect MCP
    const testRequest = {
      jsonrpc: "2.0",
      method: "tools/list",
      id: "health-check"
    };
    
    const result = await callMCP(testRequest);
    
    if (result && result.result) {
      res.json({ 
        status: 'healthy',
        message: 'MCP server is running and connected to QuantConnect',
        availableTools: result.result.tools ? result.result.tools.length : 0
      });
    } else {
      res.status(503).json({ 
        status: 'unhealthy',
        message: 'MCP server responded but may not be fully functional',
        details: result
      });
    }
  } catch (error) {
    res.status(503).json({ 
      status: 'unhealthy',
      message: 'Failed to communicate with MCP server',
      error: error.message
    });
  }
});

// MCP proxy endpoint
app.post('/mcp', async (req, res) => {
  try {
    const result = await callMCP(req.body);
    res.json(result);
  } catch (error) {
    console.error('MCP call error:', error);
    res.status(500).json({
      jsonrpc: "2.0",
      error: {
        code: -32603,
        message: "Internal error",
        data: error.message
      },
      id: req.body.id || null
    });
  }
});

// Function to call the MCP server
function callMCP(request) {
  return new Promise((resolve, reject) => {
    const mcp = spawn('docker', [
      'run',
      '--rm',
      '-i',
      '-e', `QUANTCONNECT_USER_ID=${process.env.QUANTCONNECT_USER_ID}`,
      '-e', `QUANTCONNECT_API_TOKEN=${process.env.QUANTCONNECT_API_TOKEN}`,
      '-e', `AGENT_NAME=${process.env.AGENT_NAME || 'MCP Server'}`,
      '--platform', 'linux/amd64',
      'quantconnect/mcp-server'
    ]);

    let output = '';
    let errorOutput = '';

    mcp.stdout.on('data', (data) => {
      output += data.toString();
    });

    mcp.stderr.on('data', (data) => {
      errorOutput += data.toString();
    });

    mcp.on('close', (code) => {
      if (code !== 0) {
        reject(new Error(`MCP process exited with code ${code}: ${errorOutput}`));
      } else {
        try {
          // Parse the output - MCP returns JSON-RPC responses
          const lines = output.trim().split('\n');
          const lastLine = lines[lines.length - 1];
          const result = JSON.parse(lastLine);
          resolve(result);
        } catch (error) {
          console.error('Failed to parse MCP output:', output);
          reject(new Error(`Failed to parse MCP output: ${error.message}`));
        }
      }
    });

    mcp.on('error', (error) => {
      reject(error);
    });

    // Send the request to MCP via stdin
    mcp.stdin.write(JSON.stringify(request) + '\n');
    mcp.stdin.end();
  });
}

app.listen(PORT, () => {
  console.log(`QuantConnect MCP HTTP Wrapper running on port ${PORT}`);
  console.log('Environment check:');
  console.log(`- QUANTCONNECT_USER_ID: ${process.env.QUANTCONNECT_USER_ID ? 'Set' : 'Not set'}`);
  console.log(`- QUANTCONNECT_API_TOKEN: ${process.env.QUANTCONNECT_API_TOKEN ? 'Set' : 'Not set'}`);
  console.log(`- AGENT_NAME: ${process.env.AGENT_NAME || 'MCP Server'}`);
});