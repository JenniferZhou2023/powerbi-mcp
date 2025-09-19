#!/usr/bin/env python3
"""Test the authentication logic without actually connecting"""

import os
import sys
import logging

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_auth_logic():
    """Test the authentication logic to see what connection string is generated"""
    try:
        # Change to the correct directory
        os.chdir("c:\\Users\\jenniferzhou\\Git\\powerbi-mcp")
        
        # Add src to path
        sys.path.insert(0, "src")
        
        # Import the server module
        import server
        from server import PowerBIConnector
        
        # Create connector
        connector = PowerBIConnector()
        
        # Test the exact parameters Claude Desktop would send
        xmla_endpoint = "powerbi://api.powerbi.com/v1.0/myorg/forecastPOC-Hackathon2025"
        initial_catalog = "forecastPOC"
        
        print(f"Testing authentication logic with:")
        print(f"  xmla_endpoint: {xmla_endpoint}")
        print(f"  initial_catalog: {initial_catalog}")
        print(f"  tenant_id: None")
        print(f"  client_id: None")
        print(f"  client_secret: None")
        print()
        
        # Simulate the authentication logic without actually connecting
        tenant_id = None
        client_id = None
        client_secret = None
        
        # Build connection string based on available credentials (copied from server.py)
        if client_secret and tenant_id and client_id:
            # Service Principal authentication with secret
            auth_part = f"User ID=app:{client_id}@{tenant_id};Password={client_secret};"
            print("✅ Would use: Service Principal authentication with client secret")
        elif tenant_id and client_id:
            # Service Principal without secret - try integrated auth
            auth_part = f"User ID=app:{client_id}@{tenant_id};"
            print("✅ Would use: Service Principal authentication without client secret")
        else:
            # Windows Integrated Authentication
            auth_part = "Integrated Security=SSPI;"
            print("✅ Would use: Windows Integrated Authentication")
        
        connection_string = (
            f"Provider=MSOLAP;"
            f"Data Source={xmla_endpoint};"
            f"Initial Catalog={initial_catalog};"
            f"{auth_part}"
        )
        
        print(f"\n🔗 Generated connection string:")
        print(f"  {connection_string}")
        
        print(f"\n📊 This should connect using Windows Integrated Authentication")
        print(f"   (no Azure AD libraries should be needed)")
        
    except Exception as e:
        logger.error(f"❌ Error during auth logic test: {e}", exc_info=True)
        return False
    
    return True

if __name__ == "__main__":
    test_auth_logic()
