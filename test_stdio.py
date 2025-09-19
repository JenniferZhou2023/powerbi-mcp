#!/usr/bin/env python3
"""Test script to verify stdio MCP protocol communication"""

import json
import subprocess
import sys
import time

def test_stdio_connection():
    """Test basic MCP protocol communication via stdio"""
    
    # Start the server process
    process = subprocess.Popen(
        [sys.executable, "src/server.py", "--stdio"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        cwd="c:\\Users\\jenniferzhou\\Git\\powerbi-mcp",
        bufsize=0  # Unbuffered
    )
    
    # Send initialization request
    init_request = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2024-11-05",
            "capabilities": {
                "roots": {
                    "listChanged": True
                },
                "sampling": {}
            },
            "clientInfo": {
                "name": "test-client",
                "version": "1.0.0"
            }
        }
    }
    
    try:
        # Send the request
        request_line = json.dumps(init_request) + "\n"
        print(f"Sending: {request_line.strip()}")
        
        process.stdin.write(request_line)
        process.stdin.flush()
        
        # Wait a bit for the server to start up and process the request
        time.sleep(5)
        
        # Try to read response with timeout
        if sys.platform == "win32":
            # On Windows, we need to handle this differently
            # Try to read with a timeout
            response_line = process.stdout.readline()
            if response_line:
                print(f"Received: {response_line.strip()}")
                try:
                    response = json.loads(response_line)
                    if "result" in response:
                        print("✅ MCP initialization successful!")
                        print(f"Server capabilities: {response['result'].get('capabilities', {})}")
                    else:
                        print(f"❌ Unexpected response: {response}")
                except json.JSONDecodeError as e:
                    print(f"❌ Invalid JSON response: {e}")
            else:
                print("❌ No response received")
        else:
            # Non-Windows platforms can use select
            import select
            ready, _, _ = select.select([process.stdout], [], [], 5.0)
            if ready:
                response_line = process.stdout.readline()
                if response_line:
                    print(f"Received: {response_line.strip()}")
                    try:
                        response = json.loads(response_line)
                        if "result" in response:
                            print("✅ MCP initialization successful!")
                            print(f"Server capabilities: {response['result'].get('capabilities', {})}")
                        else:
                            print(f"❌ Unexpected response: {response}")
                    except json.JSONDecodeError as e:
                        print(f"❌ Invalid JSON response: {e}")
                else:
                    print("❌ No response received")
            else:
                print("❌ Timeout waiting for response")
            
        # Check for any errors
        if process.stderr:
            stderr_output = ""
            while True:
                try:
                    line = process.stderr.readline()
                    if not line:
                        break
                    stderr_output += line
                except:
                    break
            
            if stderr_output:
                print(f"Server stderr: {stderr_output}")
            
    except Exception as e:
        print(f"❌ Error during test: {e}")
        import traceback
        traceback.print_exc()
    finally:
        try:
            process.terminate()
            process.wait(timeout=5)
        except:
            process.kill()
            process.wait()

if __name__ == "__main__":
    test_stdio_connection()
