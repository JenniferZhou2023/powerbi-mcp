#!/usr/bin/env python3
"""Simple test to check if server initializes without hanging"""

import os
import sys
import logging

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_server_initialization():
    """Test if the server can initialize without hanging"""
    try:
        # Change to the correct directory
        os.chdir("c:\\Users\\jenniferzhou\\Git\\powerbi-mcp")
        
        # Add src to path
        sys.path.insert(0, "src")
        
        logger.info("Testing server initialization...")
        
        # Import the server module (this will run all the initialization code)
        logger.info("Importing server module...")
        import server
        
        logger.info("✅ Server module imported successfully!")
        
        # Try to create a PowerBIMCPServer instance
        logger.info("Creating PowerBIMCPServer instance...")
        from server import PowerBIMCPServer
        
        server_instance = PowerBIMCPServer()
        logger.info("✅ PowerBIMCPServer instance created successfully!")
        
        # Check if OpenAI is enabled
        openai_enabled = server_instance._openai_enabled()
        logger.info(f"OpenAI enabled: {openai_enabled}")
        
        logger.info("✅ All initialization tests passed!")
        
    except Exception as e:
        logger.error(f"❌ Error during server initialization: {e}", exc_info=True)
        return False
    
    return True

if __name__ == "__main__":
    success = test_server_initialization()
    if success:
        print("✅ Server initialization test passed")
    else:
        print("❌ Server initialization test failed")
        sys.exit(1)
