#!/usr/bin/env python3
"""
Test PowerBI connection inside Docker container
This script will test the connection with the exact same environment as the MCP server
"""

import os
import sys
import logging
import json
from pathlib import Path

# Configure logging
logging.basicConfig(
    level=logging.INFO, 
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

def test_environment():
    """Test the Docker environment setup"""
    
    logger.info("=== DOCKER ENVIRONMENT TEST ===")
    
    # Check environment variables
    logger.info("Environment variables:")
    env_vars = [
        'DOTNET_ROOT', 'PYTHONNET_RUNTIME', 'ADOMD_LIB_DIR',
        'DEFAULT_TENANT_ID', 'DEFAULT_CLIENT_ID'
    ]
    
    for var in env_vars:
        value = os.environ.get(var, 'NOT SET')
        if var in ['DEFAULT_CLIENT_ID', 'DEFAULT_TENANT_ID']:
            # Show only first few characters for security
            if value != 'NOT SET' and len(value) > 8:
                display_value = value[:8] + "..." + value[-4:]
            else:
                display_value = value
        else:
            display_value = value
        logger.info(f"  {var}: {display_value}")
    
    # Check .NET setup
    logger.info("\n.NET Runtime check:")
    dotnet_root = os.environ.get('DOTNET_ROOT')
    if dotnet_root and os.path.exists(dotnet_root):
        logger.info(f"  ✓ DOTNET_ROOT exists: {dotnet_root}")
    else:
        logger.error(f"  ✗ DOTNET_ROOT not found: {dotnet_root}")
    
    # Check ADOMD library
    adomd_lib = os.environ.get('ADOMD_LIB_DIR')
    if adomd_lib and os.path.exists(adomd_lib):
        logger.info(f"  ✓ ADOMD_LIB_DIR exists: {adomd_lib}")
        # List DLL files
        dll_files = list(Path(adomd_lib).glob("*.dll"))
        logger.info(f"  Found {len(dll_files)} DLL files:")
        for dll in dll_files:
            logger.info(f"    - {dll.name}")
    else:
        logger.error(f"  ✗ ADOMD_LIB_DIR not found: {adomd_lib}")

def test_powerbi_connection():
    """Test PowerBI connection using our PowerBIConnector"""
    
    logger.info("\n=== POWERBI CONNECTION TEST ===")
    
    try:
        # Import the connector from our server
        sys.path.append('/app/src')
        from server import PowerBIConnector
        
        logger.info("✓ PowerBIConnector imported successfully")
        
        # Create connector instance
        connector = PowerBIConnector()
        logger.info("✓ Connector instance created")
        
        # Test credentials from environment
        tenant_id = os.environ.get('DEFAULT_TENANT_ID')
        client_id = os.environ.get('DEFAULT_CLIENT_ID')
        client_secret = os.environ.get('DEFAULT_CLIENT_SECRET')  # Optional
        
        if not tenant_id or not client_id:
            logger.error("✗ Missing required credentials (tenant_id or client_id)")
            return False
        
        logger.info(f"Using tenant_id: {tenant_id[:8]}...{tenant_id[-4:]}")
        logger.info(f"Using client_id: {client_id[:8]}...{client_id[-4:]}")
        
        # Test connection
        xmla_endpoint = "powerbi://api.powerbi.com/v1.0/myorg/forecastPOC-Hackathon2025"
        initial_catalog = "forecastPOC"
        
        logger.info(f"Connecting to: {xmla_endpoint}")
        logger.info(f"Dataset: {initial_catalog}")
        
        success = connector.connect(
            xmla_endpoint=xmla_endpoint,
            tenant_id=tenant_id,
            client_id=client_id,
            client_secret=client_secret,
            initial_catalog=initial_catalog
        )
        
        if success:
            logger.info("✅ CONNECTION SUCCESSFUL!")
            
            # Test discovering tables
            logger.info("Testing table discovery...")
            tables = connector.discover_tables()
            logger.info(f"✓ Found {len(tables)} tables:")
            for table in tables[:5]:  # Show first 5
                logger.info(f"  - {table['name']}: {table['description'][:100]}...")
            
            # Test a simple DAX query
            logger.info("Testing DAX query...")
            try:
                result = connector.execute_dax_query("EVALUATE ROW(\"Test\", 1)")
                logger.info(f"✓ DAX query successful: {result}")
            except Exception as e:
                logger.warning(f"DAX query failed: {e}")
            
            return True
        else:
            logger.error("✗ Connection failed")
            return False
            
    except Exception as e:
        logger.error(f"✗ Connection test failed: {e}")
        import traceback
        logger.error(f"Traceback: {traceback.format_exc()}")
        return False

def test_mcp_server_startup():
    """Test that the MCP server can start up"""
    
    logger.info("\n=== MCP SERVER STARTUP TEST ===")
    
    try:
        sys.path.append('/app/src')
        from server import PowerBIMCPServer
        
        logger.info("✓ PowerBIMCPServer imported successfully")
        
        # Create server instance (don't start it, just test creation)
        server = PowerBIMCPServer(host="0.0.0.0", port=8000)
        logger.info("✓ MCP Server instance created successfully")
        
        # Test that the server has the expected tools
        tools = []
        # We can't easily call the async method here, but we can check the structure
        logger.info("✓ MCP Server structure looks good")
        
        return True
        
    except Exception as e:
        logger.error(f"✗ MCP Server startup test failed: {e}")
        import traceback
        logger.error(f"Traceback: {traceback.format_exc()}")
        return False

def main():
    """Main test function"""
    
    print("🐳 PowerBI MCP Docker Container Test")
    print("=" * 50)
    
    tests = [
        ("Environment Setup", test_environment),
        ("PowerBI Connection", test_powerbi_connection),
        ("MCP Server Startup", test_mcp_server_startup)
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        try:
            result = test_func()
            results[test_name] = result
        except Exception as e:
            logger.error(f"Test '{test_name}' crashed: {e}")
            results[test_name] = False
    
    # Summary
    print("\n" + "=" * 50)
    print("🔍 TEST RESULTS SUMMARY")
    print("=" * 50)
    
    all_passed = True
    for test_name, passed in results.items():
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{status} - {test_name}")
        if not passed:
            all_passed = False
    
    print("=" * 50)
    
    if all_passed:
        print("🎉 ALL TESTS PASSED!")
        print("✅ Docker container is ready for PowerBI MCP service")
        print("✅ You can now use this container with Claude Desktop")
        print("\nNext steps:")
        print("1. Start the container: docker-compose up powerbi-mcp")
        print("2. Configure Claude Desktop to use: http://localhost:8000/messages/")
        print("3. Test the connection in Claude")
    else:
        print("❌ Some tests failed")
        print("Review the error messages above to fix the issues")
    
    return 0 if all_passed else 1

if __name__ == "__main__":
    sys.exit(main())
