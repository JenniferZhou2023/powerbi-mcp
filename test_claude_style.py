#!/usr/bin/env python3
"""Test script to verify the server works in stdio mode like Claude Desktop would use it"""

import subprocess
import json
import sys
import os
import time
import threading
from queue import Queue, Empty

def read_output(process, queue):
    """Read output from process in a separate thread"""
    try:
        while True:
            line = process.stdout.readline()
            if not line:
                break
            queue.put(('stdout', line.strip()))
    except Exception as e:
        queue.put(('error', str(e)))

def read_error(process, queue):
    """Read stderr from process in a separate thread"""
    try:
        while True:
            line = process.stderr.readline()
            if not line:
                break
            queue.put(('stderr', line.strip()))
    except Exception as e:
        queue.put(('error', str(e)))

def test_claude_desktop_style():
    """Test the server exactly like Claude Desktop would"""
    
    print("🧪 Testing PowerBI MCP Server in Claude Desktop style...")
    
    # Start the server process exactly like Claude Desktop does
    env = os.environ.copy()
    env['PYTHONPATH'] = 'C:/Users/jenniferzhou/Git/powerbi-mcp'
    env['OPENAI_API_KEY'] = 'your-openai-api-key-here'  # Replace with your actual API key
    
    try:
        process = subprocess.Popen(
            ['python', 'C:/Users/jenniferzhou/Git/powerbi-mcp/src/server.py', '--stdio'],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=env,
            bufsize=0
        )
        
        # Setup queues and threads for non-blocking I/O
        output_queue = Queue()
        stdout_thread = threading.Thread(target=read_output, args=(process, output_queue))
        stderr_thread = threading.Thread(target=read_error, args=(process, output_queue))
        
        stdout_thread.daemon = True
        stderr_thread.daemon = True
        stdout_thread.start()
        stderr_thread.start()
        
        print("📡 Server started, sending initialization request...")
        
        # Send MCP initialization request
        init_request = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {
                    "roots": {
                        "listChanged": True
                    }
                },
                "clientInfo": {
                    "name": "claude-desktop",
                    "version": "1.0.0"
                }
            }
        }
        
        request_line = json.dumps(init_request) + "\n"
        print(f"📤 Sending: {json.dumps(init_request, indent=2)}")
        
        process.stdin.write(request_line)
        process.stdin.flush()
        
        # Wait for response with timeout
        response_received = False
        timeout = 10  # 10 second timeout
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            try:
                msg_type, content = output_queue.get(timeout=0.1)
                
                if msg_type == 'stdout' and content:
                    print(f"📥 Received: {content}")
                    try:
                        response = json.loads(content)
                        if response.get('id') == 1 and 'result' in response:
                            print("✅ MCP initialization successful!")
                            print(f"🎯 Server capabilities: {json.dumps(response['result'].get('capabilities', {}), indent=2)}")
                            response_received = True
                            break
                        elif 'error' in response:
                            print(f"❌ Server returned error: {response['error']}")
                            break
                    except json.JSONDecodeError:
                        # Might be a log message, not JSON
                        print(f"📝 Server log: {content}")
                        
                elif msg_type == 'stderr' and content:
                    print(f"🚨 Server stderr: {content}")
                    
                elif msg_type == 'error':
                    print(f"💥 Thread error: {content}")
                    break
                    
            except Empty:
                continue
        
        if not response_received:
            print("⏰ Timeout waiting for server response")
            
        # Send a tools list request to test functionality
        if response_received:
            print("\n🔧 Testing tools list...")
            tools_request = {
                "jsonrpc": "2.0", 
                "id": 2,
                "method": "tools/list"
            }
            
            request_line = json.dumps(tools_request) + "\n"
            print(f"📤 Sending: {json.dumps(tools_request, indent=2)}")
            
            process.stdin.write(request_line)
            process.stdin.flush()
            
            # Wait for tools response
            start_time = time.time()
            while time.time() - start_time < 5:
                try:
                    msg_type, content = output_queue.get(timeout=0.1)
                    if msg_type == 'stdout' and content:
                        try:
                            response = json.loads(content)
                            if response.get('id') == 2:
                                print("✅ Tools list received!")
                                result = response.get('result', {})
                                tools = result.get('tools', [])
                                print(f"📋 Full result: {json.dumps(result, indent=2)}")
                                print(f"🛠️  Available tools: {[tool['name'] for tool in tools]}")
                                if not tools:
                                    print("⚠️  No tools found - this might indicate an issue")
                                break
                        except json.JSONDecodeError:
                            print(f"📝 Server log: {content}")
                except Empty:
                    continue
        
        print("\n🏁 Test completed!")
        
    except Exception as e:
        print(f"💥 Error during test: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        try:
            if 'process' in locals():
                process.terminate()
                process.wait(timeout=5)
        except:
            if 'process' in locals():
                process.kill()

if __name__ == "__main__":
    test_claude_desktop_style()
