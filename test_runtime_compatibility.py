#!/usr/bin/env python3
"""
PowerBI MCP Server - Runtime Environment Compatible Version
This version works with the existing .NET runtime that's already loaded.
"""

import sys
import os
import platform
import logging
import json
import asyncio
from pathlib import Path

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

def setup_dotnet_environment():
    """Setup .NET environment paths before importing any .NET libraries"""
    
    # Add NuGet package paths to sys.path
    nuget_paths = [
        os.path.expanduser(r"~\.nuget\packages"),
        r"C:\.tools\.nuget\packages"
    ]
    
    assembly_paths = []
    
    for nuget_path in nuget_paths:
        if os.path.exists(nuget_path):
            paths_to_add = [
                os.path.join(nuget_path, "microsoft.analysisservices.adomdclient.netcore.retail.amd64", "19.84.1", "lib", "netcoreapp3.0"),
                os.path.join(nuget_path, "microsoft.identity.client", "4.56.0", "lib", "net6.0"),
                os.path.join(nuget_path, "microsoft.identitymodel.abstractions", "6.22.0", "lib", "net6.0"),
                os.path.join(nuget_path, "system.configuration.configurationmanager", "9.0.7", "lib", "net8.0")
            ]
            
            for path in paths_to_add:
                if os.path.exists(path) and path not in sys.path:
                    sys.path.append(path)
                    assembly_paths.append(path)
                    logger.info(f"Added to sys.path: {path}")
    
    return assembly_paths

def test_adomd_functionality():
    """Test ADOMD functionality with the current runtime"""
    
    logger.info("Testing ADOMD functionality...")
    
    try:
        # Setup environment first
        assembly_paths = setup_dotnet_environment()
        
        # Import required modules
        import clr
        from pyadomd import Pyadomd
        
        # Load assemblies explicitly
        logger.info("Loading .NET assemblies...")
        
        # Find and load ADOMD assembly
        adomd_dll = None
        for path in assembly_paths:
            dll_path = os.path.join(path, "Microsoft.AnalysisServices.AdomdClient.dll")
            if os.path.exists(dll_path):
                adomd_dll = dll_path
                break
        
        if not adomd_dll:
            raise Exception("Microsoft.AnalysisServices.AdomdClient.dll not found")
        
        logger.info(f"Loading ADOMD from: {adomd_dll}")
        clr.AddReference(adomd_dll)
        
        # Test basic ADOMD functionality
        logger.info("Testing ADOMD connection object creation...")
        
        # Create a test connection string (won't actually connect)
        test_conn_str = "Provider=MSOLAP;Data Source=localhost;Initial Catalog=test;"
        
        with Pyadomd(test_conn_str) as conn:
            logger.info("✓ Pyadomd connection object created successfully")
            
            # Test if we can create a cursor
            cursor = conn.cursor()
            logger.info("✓ Cursor created successfully")
            cursor.close()
            
        logger.info("✓ ADOMD functionality test PASSED")
        return True
        
    except Exception as e:
        logger.error(f"✗ ADOMD functionality test failed: {e}")
        import traceback
        logger.error(f"Traceback: {traceback.format_exc()}")
        return False

def test_authentication_libraries():
    """Test if authentication libraries can be loaded"""
    
    logger.info("Testing authentication libraries...")
    
    try:
        import clr
        
        # Test Microsoft.Identity.Client
        identity_dll = None
        nuget_paths = [r"C:\.tools\.nuget\packages"]
        
        for nuget_path in nuget_paths:
            dll_path = os.path.join(nuget_path, "microsoft.identity.client", "4.56.0", "lib", "net6.0", "Microsoft.Identity.Client.dll")
            if os.path.exists(dll_path):
                identity_dll = dll_path
                break
        
        if identity_dll:
            logger.info(f"Loading Microsoft.Identity.Client from: {identity_dll}")
            clr.AddReference(identity_dll)
            
            # Try to import and use the authentication library
            from Microsoft.Identity.Client import PublicClientApplicationBuilder
            logger.info("✓ Microsoft.Identity.Client loaded successfully")
            
            # Test creating a public client application
            app = PublicClientApplicationBuilder.Create("test-client-id").Build()
            logger.info("✓ PublicClientApplication created successfully")
            
        # Test Microsoft.IdentityModel.Abstractions
        abstractions_dll = None
        for nuget_path in nuget_paths:
            dll_path = os.path.join(nuget_path, "microsoft.identitymodel.abstractions", "6.22.0", "lib", "net6.0", "Microsoft.IdentityModel.Abstractions.dll")
            if os.path.exists(dll_path):
                abstractions_dll = dll_path
                break
        
        if abstractions_dll:
            logger.info(f"Loading Microsoft.IdentityModel.Abstractions from: {abstractions_dll}")
            clr.AddReference(abstractions_dll)
            logger.info("✓ Microsoft.IdentityModel.Abstractions loaded successfully")
        
        logger.info("✓ Authentication libraries test PASSED")
        return True
        
    except Exception as e:
        logger.error(f"✗ Authentication libraries test failed: {e}")
        import traceback
        logger.error(f"Traceback: {traceback.format_exc()}")
        return False

def test_powerbi_connection():
    """Test actual PowerBI connection with provided credentials"""
    
    logger.info("Testing PowerBI connection...")
    
    # Test credentials from the user
    credentials = {
        "xmla_endpoint": "powerbi://api.powerbi.com/v1.0/myorg/forecastPOC-Hackathon2025",
        "initial_catalog": "forecastPOC",
        "tenant_id": "72f988bf-86f1-41af-91ab-2d7cd011db47",
        "client_id": "58e3c94d-68ce-447e-bd30-e37ec6e254a5"
    }
    
    try:
        # Setup environment
        setup_dotnet_environment()
        
        from pyadomd import Pyadomd
        
        # Build connection string for Service Principal authentication
        connection_string = (
            f"Provider=MSOLAP;"
            f"Data Source={credentials['xmla_endpoint']};"
            f"Initial Catalog={credentials['initial_catalog']};"
            f"User ID=app:{credentials['client_id']}@{credentials['tenant_id']};"
        )
        
        logger.info(f"Testing connection to: {credentials['xmla_endpoint']}")
        logger.info(f"Dataset: {credentials['initial_catalog']}")
        logger.info(f"Using Service Principal: {credentials['client_id']}")
        
        # Attempt connection
        with Pyadomd(connection_string) as conn:
            logger.info("✓ Connection established successfully!")
            
            # Test a simple query
            cursor = conn.cursor()
            cursor.execute("SELECT 1 as TestValue")
            result = cursor.fetchone()
            cursor.close()
            
            logger.info(f"✓ Test query successful: {result}")
            
        logger.info("✓ PowerBI connection test PASSED")
        return True
        
    except Exception as e:
        logger.error(f"✗ PowerBI connection test failed: {e}")
        
        # Provide detailed error analysis
        error_msg = str(e).lower()
        if "authentication" in error_msg or "login" in error_msg:
            logger.error("AUTHENTICATION ERROR: The service principal may need additional permissions.")
            logger.error("Try these steps:")
            logger.error("1. Ensure the service principal has 'Admin' role in the PowerBI workspace")
            logger.error("2. Check if tenant admin has enabled service principal access in PowerBI settings")
            logger.error("3. Verify the service principal has been granted consent for PowerBI APIs")
        elif "catalog" in error_msg or "database" in error_msg:
            logger.error("CATALOG ERROR: The dataset name may be incorrect or inaccessible.")
        elif "endpoint" in error_msg or "source" in error_msg:
            logger.error("ENDPOINT ERROR: Check the XMLA endpoint URL format.")
        
        import traceback
        logger.error(f"Traceback: {traceback.format_exc()}")
        return False

def main():
    """Main test function"""
    
    print("=" * 80)
    print("POWERBI MCP RUNTIME COMPATIBILITY TEST")
    print("=" * 80)
    
    success_count = 0
    total_tests = 3
    
    # Test 1: ADOMD functionality
    print("\n1. Testing ADOMD functionality...")
    if test_adomd_functionality():
        success_count += 1
    
    # Test 2: Authentication libraries
    print("\n2. Testing authentication libraries...")
    if test_authentication_libraries():
        success_count += 1
    
    # Test 3: PowerBI connection
    print("\n3. Testing PowerBI connection...")
    if test_powerbi_connection():
        success_count += 1
    
    # Summary
    print("\n" + "=" * 80)
    print(f"TEST SUMMARY: {success_count}/{total_tests} tests passed")
    print("=" * 80)
    
    if success_count == total_tests:
        print("✓ ALL TESTS PASSED - PowerBI MCP should work in Claude Desktop!")
        print("\nNext steps:")
        print("1. The server should work with your provided credentials")
        print("2. Make sure the service principal has proper permissions")
        print("3. Test in Claude Desktop with the MCP configuration")
    else:
        print("✗ Some tests failed - additional troubleshooting needed")
        print("\nRecommendations:")
        if success_count >= 2:
            print("- Most components work, likely a permissions issue")
            print("- Check PowerBI workspace admin settings")
            print("- Verify service principal permissions")
        else:
            print("- Runtime environment needs configuration")
            print("- Consider using Docker alternative")

if __name__ == "__main__":
    main()
