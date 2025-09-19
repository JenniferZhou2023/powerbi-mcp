#!/usr/bin/env python3
"""
Test script to check if we're running in an Azure environment
that supports Managed Identity authentication.
"""

import os
import sys
import requests
import logging
from typing import Optional

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

def check_azure_environment() -> dict:
    """Check if we're running in an Azure environment that supports Managed Identity"""
    results = {
        "is_azure_environment": False,
        "managed_identity_available": False,
        "azure_services": [],
        "recommendations": []
    }
    
    # Check Azure-specific environment variables
    azure_env_vars = [
        "AZURE_CLIENT_ID",
        "AZURE_CLIENT_SECRET", 
        "AZURE_TENANT_ID",
        "MSI_ENDPOINT",
        "MSI_SECRET",
        "IDENTITY_ENDPOINT",
        "IDENTITY_HEADER",
        "AZURE_POD_IDENTITY_AUTHORITY_HOST",
        "WEBSITE_SITE_NAME",  # Azure App Service
        "COMPUTERNAME",       # Azure VM pattern
    ]
    
    found_env_vars = []
    for var in azure_env_vars:
        if os.getenv(var):
            found_env_vars.append(f"{var}={os.getenv(var)[:10]}..." if len(os.getenv(var)) > 10 else f"{var}={os.getenv(var)}")
    
    if found_env_vars:
        results["azure_services"].extend(found_env_vars)
        results["is_azure_environment"] = True
        logger.info(f"Found Azure environment variables: {found_env_vars}")
    
    # Check for Azure Instance Metadata Service (IMDS)
    try:
        logger.info("Checking Azure Instance Metadata Service (IMDS)...")
        response = requests.get(
            "http://169.254.169.254/metadata/instance?api-version=2021-02-01",
            headers={"Metadata": "true"},
            timeout=5
        )
        if response.status_code == 200:
            results["is_azure_environment"] = True
            results["azure_services"].append("Azure IMDS available")
            logger.info("✅ Azure IMDS is available - running in Azure VM/VMSS")
            
            # Try to get a token using Managed Identity
            try:
                token_response = requests.get(
                    "http://169.254.169.254/metadata/identity/oauth2/token",
                    headers={"Metadata": "true"},
                    params={
                        "api-version": "2018-02-01",
                        "resource": "https://analysis.windows.net/powerbi/api"
                    },
                    timeout=5
                )
                if token_response.status_code == 200:
                    results["managed_identity_available"] = True
                    results["azure_services"].append("Managed Identity token available")
                    logger.info("✅ Managed Identity authentication is available")
                else:
                    logger.warning(f"❌ Managed Identity token request failed: {token_response.status_code}")
            except Exception as e:
                logger.warning(f"❌ Managed Identity token test failed: {e}")
        else:
            logger.info("❌ Azure IMDS not available - not running in Azure VM/VMSS")
    except Exception as e:
        logger.info(f"❌ Azure IMDS check failed: {e}")
    
    # Check for Azure App Service
    if os.getenv("WEBSITE_SITE_NAME"):
        results["is_azure_environment"] = True
        results["azure_services"].append(f"Azure App Service: {os.getenv('WEBSITE_SITE_NAME')}")
        logger.info(f"✅ Running in Azure App Service: {os.getenv('WEBSITE_SITE_NAME')}")
        
        # App Service has different Managed Identity endpoint
        try:
            msi_endpoint = os.getenv("MSI_ENDPOINT")
            msi_secret = os.getenv("MSI_SECRET")
            if msi_endpoint and msi_secret:
                token_response = requests.get(
                    msi_endpoint,
                    headers={"Secret": msi_secret},
                    params={
                        "api-version": "2017-09-01",
                        "resource": "https://analysis.windows.net/powerbi/api"
                    },
                    timeout=5
                )
                if token_response.status_code == 200:
                    results["managed_identity_available"] = True
                    results["azure_services"].append("App Service Managed Identity available")
                    logger.info("✅ App Service Managed Identity is available")
        except Exception as e:
            logger.warning(f"❌ App Service Managed Identity test failed: {e}")
    
    # Check for Azure Container Instances
    try:
        # ACI has specific metadata endpoint
        aci_response = requests.get(
            "http://169.254.169.254/metadata/instance/compute?api-version=2019-06-01", 
            headers={"Metadata": "true"},
            timeout=5
        )
        if aci_response.status_code == 200:
            data = aci_response.json()
            if data.get("provider") == "Microsoft.ContainerInstance":
                results["is_azure_environment"] = True
                results["azure_services"].append("Azure Container Instances")
                logger.info("✅ Running in Azure Container Instances")
    except Exception as e:
        logger.debug(f"ACI check failed: {e}")
    
    # Generate recommendations
    if results["managed_identity_available"]:
        results["recommendations"].append("✅ Use Managed Identity authentication - no secrets required!")
        results["recommendations"].append("✅ Update your PowerBI MCP server to use Managed Identity")
    elif results["is_azure_environment"]:
        results["recommendations"].append("⚠️  You're in Azure but Managed Identity isn't configured")
        results["recommendations"].append("🔧 Enable Managed Identity for your Azure resource")
        results["recommendations"].append("🔧 Grant PowerBI permissions to the Managed Identity")
    else:
        results["recommendations"].append("❌ Not running in Azure environment")
        results["recommendations"].append("💡 Consider deploying to Azure VM, App Service, or Container Instances")
        results["recommendations"].append("💡 Alternative: Use PowerBI REST APIs instead of ADOMD.NET")
        results["recommendations"].append("💡 Alternative: Use user delegation authentication")
    
    return results

def main():
    """Main function to run Azure environment checks"""
    logger.info("🔍 Checking for Azure environment and Managed Identity support...")
    logger.info("=" * 50)
    
    results = check_azure_environment()
    
    logger.info("\n" + "=" * 50)
    logger.info("📊 AZURE ENVIRONMENT ANALYSIS")
    logger.info("=" * 50)
    
    logger.info(f"🌐 Azure Environment: {'✅ YES' if results['is_azure_environment'] else '❌ NO'}")
    logger.info(f"🔐 Managed Identity: {'✅ AVAILABLE' if results['managed_identity_available'] else '❌ NOT AVAILABLE'}")
    
    if results["azure_services"]:
        logger.info("\n🔧 Azure Services Detected:")
        for service in results["azure_services"]:
            logger.info(f"   • {service}")
    
    logger.info("\n💡 Recommendations:")
    for recommendation in results["recommendations"]:
        logger.info(f"   {recommendation}")
    
    logger.info("\n" + "=" * 50)
    
    if results["managed_identity_available"]:
        logger.info("🎉 GREAT NEWS: Managed Identity is available!")
        logger.info("   You can use PowerBI without client secrets or certificates!")
        return 0
    elif results["is_azure_environment"]:
        logger.info("⚠️  You're in Azure but need to configure Managed Identity")
        return 1
    else:
        logger.info("❌ Not in Azure environment - consider alternative options")
        return 2

if __name__ == "__main__":
    sys.exit(main())
