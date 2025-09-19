#!/usr/bin/env python3
"""
PowerBI MCP Server - Fixed Assembly Loading Version
This version loads .NET assemblies in the correct order before importing pyadomd.
"""

import sys
import os
import platform
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

def load_dotnet_assemblies():
    """Load .NET assemblies in the correct order"""
    
    logger.info("Loading .NET assemblies...")
    
    # Add NuGet package paths to sys.path FIRST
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
                    sys.path.insert(0, path)  # Insert at beginning for priority
                    assembly_paths.append(path)
                    logger.info(f"Added to sys.path: {path}")
    
    # Now import clr and load assemblies
    try:
        import clr
        logger.info("✓ clr imported successfully")
        
        # Load assemblies in dependency order
        assemblies_to_load = [
            ("System.Configuration.ConfigurationManager.dll", "System configuration support"),
            ("Microsoft.IdentityModel.Abstractions.dll", "Identity model abstractions"),
            ("Microsoft.Identity.Client.dll", "Microsoft Identity client"),
            ("Microsoft.AnalysisServices.AdomdClient.dll", "ADOMD client")
        ]
        
        for dll_name, description in assemblies_to_load:
            loaded = False
            for path in assembly_paths:
                dll_path = os.path.join(path, dll_name)
                if os.path.exists(dll_path):
                    try:
                        clr.AddReference(dll_path)
                        logger.info(f"✓ Loaded {description}: {dll_path}")
                        loaded = True
                        break
                    except Exception as e:
                        logger.warning(f"Failed to load {dll_name} from {dll_path}: {e}")
            
            if not loaded:
                logger.error(f"✗ Could not load {dll_name}")
                return False
        
        return True
        
    except Exception as e:
        logger.error(f"Failed to load .NET assemblies: {e}")
        import traceback
        logger.error(f"Traceback: {traceback.format_exc()}")
        return False

def test_powerbi_connection_direct():
    """Test PowerBI connection using direct .NET calls"""
    
    logger.info("Testing PowerBI connection with direct .NET calls...")
    
    try:
        # Import .NET types directly
        from Microsoft.AnalysisServices.AdomdClient import AdomdConnection
        logger.info("✓ AdomdConnection imported successfully")
        
        # Test credentials
        credentials = {
            "xmla_endpoint": "powerbi://api.powerbi.com/v1.0/myorg/forecastPOC-Hackathon2025",
            "initial_catalog": "forecastPOC",
            "tenant_id": "72f988bf-86f1-41af-91ab-2d7cd011db47",
            "client_id": "58e3c94d-68ce-447e-bd30-e37ec6e254a5"
        }
        
        # Build connection string
        connection_string = (
            f"Provider=MSOLAP;"
            f"Data Source={credentials['xmla_endpoint']};"
            f"Initial Catalog={credentials['initial_catalog']};"
            f"User ID=app:{credentials['client_id']}@{credentials['tenant_id']};"
        )
        
        logger.info(f"Testing connection to: {credentials['xmla_endpoint']}")
        logger.info(f"Dataset: {credentials['initial_catalog']}")
        
        # Create connection object
        conn = AdomdConnection()
        conn.ConnectionString = connection_string
        
        logger.info("✓ Connection object created successfully")
        
        # Attempt to open connection
        logger.info("Attempting to open connection...")
        conn.Open()
        
        logger.info("✓ Connection opened successfully!")
        
        # Test a simple query
        from Microsoft.AnalysisServices.AdomdClient import AdomdCommand
        cmd = AdomdCommand("SELECT 1 as TestValue", conn)
        result = cmd.ExecuteScalar()
        
        logger.info(f"✓ Test query successful: {result}")
        
        # Close connection
        conn.Close()
        logger.info("✓ Connection closed successfully")
        
        return True
        
    except Exception as e:
        logger.error(f"✗ PowerBI connection failed: {e}")
        
        # Analyze the error
        error_msg = str(e).lower()
        if "authentication" in error_msg or "login" in error_msg or "unauthorized" in error_msg:
            logger.error("\n🔐 AUTHENTICATION ERROR ANALYSIS:")
            logger.error("The service principal authentication failed. This could be due to:")
            logger.error("1. Service principal doesn't have 'Admin' role in the PowerBI workspace")
            logger.error("2. Tenant admin hasn't enabled service principal access in PowerBI admin settings")
            logger.error("3. Service principal needs explicit permission for the dataset")
            logger.error("4. PowerBI XMLA endpoint access is not enabled for the workspace")
            
            logger.error("\n📋 ACTION ITEMS:")
            logger.error("1. In PowerBI Admin Portal > Tenant Settings:")
            logger.error("   - Enable 'Allow service principals to use Power BI APIs'")
            logger.error("   - Enable 'Allow service principals to use read-only admin APIs'")
            logger.error("2. In your PowerBI workspace:")
            logger.error("   - Add the service principal as 'Admin' or 'Member'")
            logger.error("3. Verify the XMLA endpoint is enabled for the workspace")
            
        elif "catalog" in error_msg or "database" in error_msg:
            logger.error("\n📊 DATASET ERROR: The dataset name may be incorrect or not accessible")
            logger.error("Check that 'forecastPOC' is the exact name of your dataset")
            
        elif "endpoint" in error_msg or "data source" in error_msg:
            logger.error("\n🔗 ENDPOINT ERROR: Check the XMLA endpoint URL")
            logger.error("The endpoint should be: powerbi://api.powerbi.com/v1.0/myorg/workspace-name")
        
        import traceback
        logger.error(f"\nFull error details:\n{traceback.format_exc()}")
        return False

def test_pyadomd_after_loading():
    """Test pyadomd after loading assemblies"""
    
    logger.info("Testing pyadomd after loading assemblies...")
    
    try:
        # Now try to import pyadomd
        from pyadomd import Pyadomd
        logger.info("✓ pyadomd imported successfully after loading assemblies")
        
        # Test creating a connection object
        test_conn_str = "Provider=MSOLAP;Data Source=localhost;Initial Catalog=test;"
        
        with Pyadomd(test_conn_str) as conn:
            logger.info("✓ Pyadomd connection object created successfully")
            cursor = conn.cursor()
            logger.info("✓ Cursor created successfully")
            cursor.close()
        
        return True
        
    except Exception as e:
        logger.error(f"✗ pyadomd test failed: {e}")
        import traceback
        logger.error(f"Traceback: {traceback.format_exc()}")
        return False

def main():
    """Main test function"""
    
    print("=" * 80)
    print("POWERBI MCP - FIXED ASSEMBLY LOADING TEST")
    print("=" * 80)
    
    # Step 1: Load .NET assemblies first
    print("\n1. Loading .NET assemblies...")
    if not load_dotnet_assemblies():
        print("✗ Failed to load .NET assemblies - cannot proceed")
        return
    
    # Step 2: Test direct .NET connection
    print("\n2. Testing direct .NET PowerBI connection...")
    direct_connection_works = test_powerbi_connection_direct()
    
    # Step 3: Test pyadomd
    print("\n3. Testing pyadomd after assembly loading...")
    pyadomd_works = test_pyadomd_after_loading()
    
    # Summary
    print("\n" + "=" * 80)
    print("FINAL RESULTS:")
    print("=" * 80)
    
    if direct_connection_works:
        print("✅ EXCELLENT! Direct .NET PowerBI connection works!")
        print("✅ Your credentials and permissions are correct!")
        print("✅ PowerBI MCP should work in Claude Desktop!")
        
        if pyadomd_works:
            print("✅ pyadomd also works - full functionality available!")
        else:
            print("⚠️  pyadomd has issues, but direct .NET calls work")
            print("    The MCP server can be modified to use direct .NET calls")
        
        print("\n🎯 NEXT STEPS:")
        print("1. The PowerBI MCP server should work with your configuration")
        print("2. Your service principal has proper permissions")
        print("3. Test in Claude Desktop with the MCP configuration")
        
    else:
        print("❌ PowerBI connection failed")
        print("❌ Review the authentication error analysis above")
        print("❌ Fix the permissions/settings before proceeding")
        
        if pyadomd_works:
            print("✅ But pyadomd works - runtime environment is OK")
        else:
            print("❌ pyadomd also failed - runtime environment issues")

if __name__ == "__main__":
    main()
