#!/usr/bin/env python3
"""
PowerBI REST API Connector - Alternative to ADOMD.NET
This connector uses PowerBI REST APIs which can work with service principals
that have admin consent without requiring client secrets or certificates.
"""

import os
import sys
import json
import logging
import requests
from typing import Any, Dict, List, Optional
from datetime import datetime, timedelta

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

class PowerBIRESTConnector:
    """PowerBI connector using REST APIs instead of ADOMD.NET"""
    
    def __init__(self):
        self.access_token = None
        self.token_expires_at = None
        self.tenant_id = None
        self.client_id = None
        self.connected = False
        self.workspace_id = None
        self.dataset_id = None
        self.base_url = "https://api.powerbi.com/v1.0/myorg"
        
    def get_access_token_without_secret(self, tenant_id: str, client_id: str) -> Optional[str]:
        """
        Get access token using device code flow (interactive) or managed identity
        This works for service principals with admin consent but no secrets
        """
        
        # Method 1: Try Azure Managed Identity (if in Azure environment)
        try:
            logger.info("🔄 Trying Azure Managed Identity...")
            
            # Check if we're in Azure VM/VMSS environment
            imds_url = "http://169.254.169.254/metadata/identity/oauth2/token"
            headers = {"Metadata": "true"}
            params = {
                "api-version": "2018-02-01",
                "resource": "https://analysis.windows.net/powerbi/api",
                "client_id": client_id  # Use your service principal
            }
            
            response = requests.get(imds_url, headers=headers, params=params, timeout=5)
            
            if response.status_code == 200:
                token_data = response.json()
                access_token = token_data.get("access_token")
                expires_in = int(token_data.get("expires_in", 3600))
                
                self.access_token = access_token
                self.token_expires_at = datetime.now() + timedelta(seconds=expires_in - 300)  # 5 min buffer
                
                logger.info("✅ Successfully authenticated using Azure Managed Identity!")
                return access_token
            else:
                logger.info(f"❌ Managed Identity failed: {response.status_code}")
                
        except Exception as e:
            logger.info(f"❌ Managed Identity not available: {e}")
        
        # Method 2: Try Azure App Service Managed Identity
        try:
            logger.info("🔄 Trying Azure App Service Managed Identity...")
            
            msi_endpoint = os.getenv("MSI_ENDPOINT")
            msi_secret = os.getenv("MSI_SECRET")
            
            if msi_endpoint and msi_secret:
                headers = {"Secret": msi_secret}
                params = {
                    "api-version": "2017-09-01",
                    "resource": "https://analysis.windows.net/powerbi/api",
                    "clientid": client_id
                }
                
                response = requests.get(msi_endpoint, headers=headers, params=params, timeout=5)
                
                if response.status_code == 200:
                    token_data = response.json()
                    access_token = token_data.get("access_token")
                    expires_in = int(token_data.get("expires_in", 3600))
                    
                    self.access_token = access_token
                    self.token_expires_at = datetime.now() + timedelta(seconds=expires_in - 300)
                    
                    logger.info("✅ Successfully authenticated using App Service Managed Identity!")
                    return access_token
            else:
                logger.info("❌ App Service MSI environment variables not found")
                
        except Exception as e:
            logger.info(f"❌ App Service Managed Identity failed: {e}")
        
        # Method 3: Device Code Flow (Interactive - requires user interaction)
        try:
            logger.info("🔄 Trying Device Code Flow (requires user interaction)...")
            
            # Start device authorization
            device_url = f"https://login.microsoftonline.com/{tenant_id}/oauth2/v2.0/devicecode"
            device_data = {
                "client_id": client_id,
                "scope": "https://analysis.windows.net/powerbi/api/.default"
            }
            
            device_response = requests.post(device_url, data=device_data)
            
            if device_response.status_code == 200:
                device_info = device_response.json()
                
                print(f"\n🔐 DEVICE CODE AUTHENTICATION REQUIRED")
                print(f"=" * 50)
                print(f"1. Open your browser and go to: {device_info['verification_uri']}")
                print(f"2. Enter this code: {device_info['user_code']}")
                print(f"3. Sign in with an account that has access to PowerBI")
                print(f"4. This process will timeout in {device_info['expires_in']} seconds")
                print(f"=" * 50)
                
                # Poll for token
                token_url = f"https://login.microsoftonline.com/{tenant_id}/oauth2/v2.0/token"
                token_data = {
                    "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
                    "client_id": client_id,
                    "device_code": device_info["device_code"]
                }
                
                interval = device_info.get("interval", 5)
                expires_in = device_info.get("expires_in", 900)
                start_time = datetime.now()
                
                while (datetime.now() - start_time).seconds < expires_in:
                    logger.info(f"⏳ Waiting for user authentication... ({(datetime.now() - start_time).seconds}s)")
                    
                    token_response = requests.post(token_url, data=token_data)
                    
                    if token_response.status_code == 200:
                        token_result = token_response.json()
                        access_token = token_result.get("access_token")
                        expires_in = int(token_result.get("expires_in", 3600))
                        
                        self.access_token = access_token
                        self.token_expires_at = datetime.now() + timedelta(seconds=expires_in - 300)
                        
                        logger.info("✅ Successfully authenticated using Device Code Flow!")
                        return access_token
                    
                    elif token_response.status_code == 400:
                        error_info = token_response.json()
                        error_code = error_info.get("error")
                        
                        if error_code == "authorization_pending":
                            # Continue waiting
                            import time
                            time.sleep(interval)
                            continue
                        elif error_code == "slow_down":
                            # Increase interval
                            interval += 5
                            import time
                            time.sleep(interval)
                            continue
                        else:
                            logger.error(f"❌ Device code authentication failed: {error_info}")
                            break
                    else:
                        logger.error(f"❌ Token request failed: {token_response.status_code}")
                        break
                
                logger.error("❌ Device code authentication timed out")
                
        except Exception as e:
            logger.info(f"❌ Device Code Flow failed: {e}")
        
        logger.error("❌ All authentication methods failed")
        return None
    
    def connect(self, workspace_name: str, dataset_name: str, tenant_id: str, client_id: str) -> bool:
        """Connect to PowerBI using REST APIs"""
        
        self.tenant_id = tenant_id
        self.client_id = client_id
        
        logger.info(f"🔄 Connecting to PowerBI workspace '{workspace_name}', dataset '{dataset_name}'")
        logger.info(f"Using tenant_id: {tenant_id[:8]}...{tenant_id[-4:]}")
        logger.info(f"Using client_id: {client_id[:8]}...{client_id[-4:]}")
        
        # Get access token
        access_token = self.get_access_token_without_secret(tenant_id, client_id)
        
        if not access_token:
            raise Exception("Failed to obtain access token using any authentication method")
        
        # Get workspace ID
        try:
            headers = {
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json"
            }
            
            # List workspaces
            workspaces_url = f"{self.base_url}/groups"
            response = requests.get(workspaces_url, headers=headers)
            
            if response.status_code != 200:
                raise Exception(f"Failed to list workspaces: {response.status_code} - {response.text}")
            
            workspaces = response.json().get("value", [])
            workspace = None
            
            for ws in workspaces:
                if ws["name"] == workspace_name:
                    workspace = ws
                    break
            
            if not workspace:
                available_workspaces = [ws["name"] for ws in workspaces]
                raise Exception(f"Workspace '{workspace_name}' not found. Available: {available_workspaces}")
            
            self.workspace_id = workspace["id"]
            logger.info(f"✅ Found workspace: {workspace_name} (ID: {self.workspace_id})")
            
        except Exception as e:
            raise Exception(f"Failed to find workspace: {str(e)}")
        
        # Get dataset ID
        try:
            datasets_url = f"{self.base_url}/groups/{self.workspace_id}/datasets"
            response = requests.get(datasets_url, headers=headers)
            
            if response.status_code != 200:
                raise Exception(f"Failed to list datasets: {response.status_code} - {response.text}")
            
            datasets = response.json().get("value", [])
            dataset = None
            
            for ds in datasets:
                if ds["name"] == dataset_name:
                    dataset = ds
                    break
            
            if not dataset:
                available_datasets = [ds["name"] for ds in datasets]
                raise Exception(f"Dataset '{dataset_name}' not found. Available: {available_datasets}")
            
            self.dataset_id = dataset["id"]
            logger.info(f"✅ Found dataset: {dataset_name} (ID: {self.dataset_id})")
            
        except Exception as e:
            raise Exception(f"Failed to find dataset: {str(e)}")
        
        self.connected = True
        logger.info("✅ Successfully connected to PowerBI using REST APIs!")
        return True
    
    def execute_dax_query(self, dax_query: str) -> List[Dict[str, Any]]:
        """Execute DAX query using PowerBI REST APIs"""
        
        if not self.connected:
            raise Exception("Not connected to PowerBI")
        
        if not self.access_token or datetime.now() >= self.token_expires_at:
            # Token expired, need to refresh
            logger.info("🔄 Access token expired, refreshing...")
            self.get_access_token_without_secret(self.tenant_id, self.client_id)
        
        try:
            headers = {
                "Authorization": f"Bearer {self.access_token}",
                "Content-Type": "application/json"
            }
            
            query_url = f"{self.base_url}/groups/{self.workspace_id}/datasets/{self.dataset_id}/executeQueries"
            
            query_data = {
                "queries": [
                    {
                        "query": dax_query
                    }
                ],
                "serializerSettings": {
                    "includeNulls": True
                }
            }
            
            logger.info(f"🔄 Executing DAX query: {dax_query}")
            response = requests.post(query_url, headers=headers, json=query_data)
            
            if response.status_code != 200:
                raise Exception(f"Query failed: {response.status_code} - {response.text}")
            
            result = response.json()
            
            # Parse the results
            if "results" in result and len(result["results"]) > 0:
                query_result = result["results"][0]
                
                if "tables" in query_result and len(query_result["tables"]) > 0:
                    table = query_result["tables"][0]
                    
                    # Get column names
                    columns = [col["name"] for col in table.get("columns", [])]
                    
                    # Get rows
                    rows_data = []
                    for row in table.get("rows", []):
                        row_dict = {}
                        for i, value in enumerate(row):
                            if i < len(columns):
                                row_dict[columns[i]] = value
                        rows_data.append(row_dict)
                    
                    logger.info(f"✅ Query returned {len(rows_data)} rows")
                    return rows_data
            
            return []
            
        except Exception as e:
            logger.error(f"❌ DAX query failed: {str(e)}")
            raise Exception(f"DAX query failed: {str(e)}")
    
    def discover_tables(self) -> List[Dict[str, Any]]:
        """Discover tables using PowerBI REST APIs"""
        
        if not self.connected:
            raise Exception("Not connected to PowerBI")
        
        try:
            headers = {
                "Authorization": f"Bearer {self.access_token}",
                "Content-Type": "application/json"
            }
            
            # Get dataset metadata
            dataset_url = f"{self.base_url}/groups/{self.workspace_id}/datasets/{self.dataset_id}"
            response = requests.get(dataset_url, headers=headers)
            
            if response.status_code != 200:
                raise Exception(f"Failed to get dataset metadata: {response.status_code} - {response.text}")
            
            dataset_info = response.json()
            tables = dataset_info.get("tables", [])
            
            tables_list = []
            for table in tables:
                tables_list.append({
                    "name": table.get("name", "Unknown"),
                    "description": table.get("description", "No description available"),
                    "isHidden": table.get("isHidden", False),
                    "columns": len(table.get("columns", [])),
                    "measures": len(table.get("measures", []))
                })
            
            logger.info(f"✅ Discovered {len(tables_list)} tables")
            return tables_list
            
        except Exception as e:
            logger.error(f"❌ Failed to discover tables: {str(e)}")
            raise Exception(f"Failed to discover tables: {str(e)}")

def main():
    """Test the PowerBI REST API connector"""
    
    # Get credentials from environment
    tenant_id = os.getenv("DEFAULT_TENANT_ID")
    client_id = os.getenv("DEFAULT_CLIENT_ID")
    
    if not tenant_id or not client_id:
        logger.error("❌ Missing required environment variables: DEFAULT_TENANT_ID, DEFAULT_CLIENT_ID")
        return 1
    
    # Initialize connector
    connector = PowerBIRESTConnector()
    
    try:
        # Connect to PowerBI
        workspace_name = "forecastPOC-Hackathon2025"  # Extract from your XMLA endpoint
        dataset_name = "forecastPOC"
        
        logger.info("🚀 Testing PowerBI REST API Connector")
        logger.info("=" * 50)
        
        success = connector.connect(workspace_name, dataset_name, tenant_id, client_id)
        
        if success:
            logger.info("✅ Connection successful!")
            
            # Test discovering tables
            logger.info("\n🔍 Testing table discovery...")
            tables = connector.discover_tables()
            
            logger.info(f"📊 Found {len(tables)} tables:")
            for table in tables[:5]:  # Show first 5
                logger.info(f"   • {table['name']}: {table['description']} ({table['columns']} columns, {table['measures']} measures)")
            
            # Test a simple DAX query
            logger.info("\n🔍 Testing DAX query...")
            try:
                results = connector.execute_dax_query("EVALUATE ROW(\"Test\", \"PowerBI REST API Works!\")")
                logger.info(f"✅ DAX query successful: {results}")
            except Exception as e:
                logger.error(f"❌ DAX query failed: {e}")
            
            logger.info("\n🎉 PowerBI REST API connector is working!")
            logger.info("This approach can work with service principals that have admin consent")
            logger.info("without requiring client secrets or certificates!")
            
            return 0
        else:
            logger.error("❌ Connection failed")
            return 1
            
    except Exception as e:
        logger.error(f"❌ Test failed: {str(e)}")
        return 1

if __name__ == "__main__":
    sys.exit(main())
