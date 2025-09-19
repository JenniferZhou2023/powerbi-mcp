#!/usr/bin/env python3
"""
Simple test script for PowerBI connection without client secret
Just provide tenant_id, client_id, XMLA endpoint and dataset name
"""

import os
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from server import PowerBIConnector

def test_simple_connection():
    """Test connection with minimal credentials"""
    print("Testing Power BI Connection (No Client Secret Required)")
    print("=" * 60)
    
    # Configuration - update these with your actual values
    TENANT_ID = "your-tenant-id-here"
    CLIENT_ID = "your-client-id-here"
    XMLA_ENDPOINT = "powerbi://api.powerbi.com/v1.0/myorg/YourWorkspaceName"
    DATASET_NAME = "YourDatasetName"
    
    print(f"Tenant ID: {TENANT_ID}")
    print(f"Client ID: {CLIENT_ID}")
    print(f"XMLA Endpoint: {XMLA_ENDPOINT}")
    print(f"Dataset: {DATASET_NAME}")
    print()
    
    # Check if values are configured
    if (TENANT_ID == "your-tenant-id-here" or 
        CLIENT_ID == "your-client-id-here" or
        XMLA_ENDPOINT == "powerbi://api.powerbi.com/v1.0/myorg/YourWorkspaceName" or
        DATASET_NAME == "YourDatasetName"):
        
        print("❌ Please update the configuration values above with your actual:")
        print("1. TENANT_ID: Your Azure AD tenant ID")
        print("2. CLIENT_ID: Your service principal client ID")
        print("3. XMLA_ENDPOINT: Your workspace XMLA endpoint")
        print("4. DATASET_NAME: Your dataset name")
        print()
        print("To find these:")
        print("- Tenant ID: Azure Portal → Azure Active Directory → Properties → Tenant ID")
        print("- Client ID: Azure Portal → Azure Active Directory → App registrations → [Your App] → Application ID")
        print("- XMLA Endpoint: Power BI Service → Workspace → Settings → Premium → XMLA Endpoint")
        print("- Dataset Name: Power BI Service → Your Workspace → Datasets")
        return False
    
    # Test connection
    try:
        connector = PowerBIConnector()
        print("🔄 Attempting connection without client secret...")
        
        # Try connection with just tenant_id and client_id (no client_secret)
        success = connector.connect(
            xmla_endpoint=XMLA_ENDPOINT,
            tenant_id=TENANT_ID,
            client_id=CLIENT_ID,
            client_secret=None,  # No client secret!
            initial_catalog=DATASET_NAME
        )
        
        if success:
            print("✅ Connection successful without client secret!")
            print("✅ Service Principal authentication working!")
            
            # Test basic query
            print("\n🔄 Testing basic table discovery...")
            try:
                tables = connector.discover_tables()
                print(f"✅ Found {len(tables)} tables in the dataset:")
                for table in tables[:5]:  # Show first 5
                    print(f"  - {table['name']}: {table.get('description', 'No description')}")
                return True
            except Exception as table_error:
                print(f"⚠️  Connection successful but table discovery failed: {table_error}")
                print("This might be a permissions issue. Check that the service principal has proper access.")
                return True  # Connection worked, just discovery failed
                
        else:
            print("❌ Connection failed")
            return False
            
    except Exception as e:
        print(f"❌ Connection error: {str(e)}")
        print("\nTroubleshooting:")
        print("1. Verify the service principal is added as Admin in the Power BI workspace")
        print("2. Check that the XMLA endpoint format is correct")
        print("3. Ensure the dataset name is exact (case sensitive)")
        print("4. Verify tenant_id and client_id are correct")
        
        # Try with Windows Integrated Authentication as fallback
        print("\n🔄 Trying Windows Integrated Authentication as fallback...")
        try:
            success = connector.connect(
                xmla_endpoint=XMLA_ENDPOINT,
                tenant_id=None,
                client_id=None,
                client_secret=None,
                initial_catalog=DATASET_NAME
            )
            if success:
                print("✅ Windows Integrated Authentication successful!")
                return True
        except Exception as e2:
            print(f"❌ Windows auth also failed: {e2}")
        
        return False

if __name__ == "__main__":
    print("Power BI MCP - Simple Connection Test")
    print("Tests connection without requiring client secrets")
    print()
    
    if test_simple_connection():
        print("\n🎉 Connection test successful!")
        print("You can now use the MCP server to connect to your Power BI dataset.")
    else:
        print("\n❌ Connection test failed.")
        print("Check the configuration and troubleshooting steps above.")
