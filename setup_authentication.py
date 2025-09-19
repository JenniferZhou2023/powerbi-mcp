#!/usr/bin/env python3
"""
PowerBI Service Principal Authentication Helper

This script helps you set up proper authentication for your service principal.
There are several authentication methods available:

1. Service Principal with Client Secret (Most Reliable)
2. Service Principal with Certificate (Advanced)
3. Service Principal with Admin Consent (No Secret Required)

This script will guide you through the setup process.
"""

import os
import json
import subprocess
import sys

def check_azure_cli():
    """Check if Azure CLI is installed and user is logged in"""
    try:
        result = subprocess.run(['az', '--version'], capture_output=True, text=True)
        if result.returncode == 0:
            print("✅ Azure CLI is installed")
            
            # Check if logged in
            result = subprocess.run(['az', 'account', 'show'], capture_output=True, text=True)
            if result.returncode == 0:
                account_info = json.loads(result.stdout)
                print(f"✅ Logged in as: {account_info.get('user', {}).get('name', 'Unknown')}")
                return True
            else:
                print("❌ Not logged into Azure CLI. Please run: az login")
                return False
        else:
            print("❌ Azure CLI not found. Please install from: https://docs.microsoft.com/en-us/cli/azure/install-azure-cli")
            return False
    except FileNotFoundError:
        print("❌ Azure CLI not found. Please install from: https://docs.microsoft.com/en-us/cli/azure/install-azure-cli")
        return False

def get_service_principal_info(client_id):
    """Get information about the service principal"""
    try:
        # Get service principal details
        result = subprocess.run([
            'az', 'ad', 'sp', 'show', 
            '--id', client_id,
            '--output', 'json'
        ], capture_output=True, text=True)
        
        if result.returncode == 0:
            sp_info = json.loads(result.stdout)
            print(f"\n📋 Service Principal Information:")
            print(f"   Display Name: {sp_info.get('displayName', 'Unknown')}")
            print(f"   App ID: {sp_info.get('appId', 'Unknown')}")
            print(f"   Object ID: {sp_info.get('id', 'Unknown')}")
            return sp_info
        else:
            print(f"❌ Could not find service principal with ID: {client_id}")
            print("   Make sure the client ID is correct and you have permissions to view it")
            return None
            
    except Exception as e:
        print(f"❌ Error getting service principal info: {e}")
        return None

def create_client_secret(client_id):
    """Create a new client secret for the service principal"""
    print(f"\n🔐 Creating new client secret for service principal...")
    
    try:
        # Create a new secret
        result = subprocess.run([
            'az', 'ad', 'app', 'credential', 'reset',
            '--id', client_id,
            '--output', 'json',
            '--years', '2'  # Valid for 2 years
        ], capture_output=True, text=True)
        
        if result.returncode == 0:
            cred_info = json.loads(result.stdout)
            client_secret = cred_info.get('password')
            
            print("✅ Client secret created successfully!")
            print(f"   🔑 Client Secret: {client_secret}")
            print("   ⚠️  IMPORTANT: Save this secret now! It won't be shown again.")
            print("   ⏰ This secret expires in 2 years")
            
            return client_secret
        else:
            print(f"❌ Failed to create client secret: {result.stderr}")
            return None
            
    except Exception as e:
        print(f"❌ Error creating client secret: {e}")
        return None

def check_powerbi_permissions(client_id):
    """Check PowerBI API permissions for the service principal"""
    print(f"\n🔍 Checking PowerBI API permissions...")
    
    try:
        # Get app registration details
        result = subprocess.run([
            'az', 'ad', 'app', 'show',
            '--id', client_id,
            '--output', 'json'
        ], capture_output=True, text=True)
        
        if result.returncode == 0:
            app_info = json.loads(result.stdout)
            required_resource_access = app_info.get('requiredResourceAccess', [])
            
            powerbi_permissions = []
            for resource in required_resource_access:
                # PowerBI Service App ID
                if resource.get('resourceAppId') == '00000009-0000-0000-c000-000000000000':
                    powerbi_permissions = resource.get('resourceAccess', [])
                    break
            
            if powerbi_permissions:
                print("✅ PowerBI API permissions found:")
                for perm in powerbi_permissions:
                    perm_id = perm.get('id')
                    perm_type = 'Application' if perm.get('type') == 'Role' else 'Delegated'
                    print(f"   - Permission ID: {perm_id} ({perm_type})")
            else:
                print("⚠️  No PowerBI API permissions found")
                print("   You may need to add PowerBI permissions to your app registration")
                
        return True
        
    except Exception as e:
        print(f"❌ Error checking permissions: {e}")
        return False

def test_connection_with_secret(tenant_id, client_id, client_secret):
    """Test PowerBI connection with the new secret"""
    print(f"\n🧪 Testing PowerBI connection with client secret...")
    
    # Update the .env.docker file with the new secret
    env_file_path = '.env.docker'
    
    try:
        # Read existing .env file
        with open(env_file_path, 'r') as f:
            lines = f.readlines()
        
        # Update or add the client secret line
        updated_lines = []
        secret_found = False
        
        for line in lines:
            if line.startswith('DEFAULT_CLIENT_SECRET=') or line.startswith('# DEFAULT_CLIENT_SECRET='):
                updated_lines.append(f'DEFAULT_CLIENT_SECRET={client_secret}\n')
                secret_found = True
            else:
                updated_lines.append(line)
        
        if not secret_found:
            updated_lines.append(f'DEFAULT_CLIENT_SECRET={client_secret}\n')
        
        # Write back to file
        with open(env_file_path, 'w') as f:
            f.writelines(updated_lines)
        
        print("✅ Updated .env.docker with client secret")
        
        # Test the connection using Docker
        print("🐳 Testing connection with Docker container...")
        result = subprocess.run([
            'docker', 'run', '--rm', 
            '--env-file', '.env.docker',
            'powerbi-mcp', 
            'python', 'test_docker_container.py'
        ], capture_output=True, text=True)
        
        if 'CONNECTION SUCCESSFUL' in result.stdout:
            print("🎉 CONNECTION TEST PASSED!")
            print("✅ Your PowerBI MCP server is ready to use with Claude Desktop")
            return True
        else:
            print("❌ Connection test failed")
            print("Output:", result.stdout[-500:])  # Show last 500 chars
            if result.stderr:
                print("Errors:", result.stderr[-500:])
            return False
            
    except Exception as e:
        print(f"❌ Error testing connection: {e}")
        return False

def main():
    """Main setup function"""
    
    print("🔧 PowerBI Service Principal Authentication Setup")
    print("=" * 60)
    
    # Get current credentials
    tenant_id = "72f988bf-86f1-41af-91ab-2d7cd011db47"
    client_id = "58e3c94d-68ce-447e-bd30-e37ec6e254a5"
    
    print(f"📋 Using your credentials:")
    print(f"   Tenant ID: {tenant_id[:8]}...{tenant_id[-4:]}")
    print(f"   Client ID: {client_id[:8]}...{client_id[-4:]}")
    
    # Check Azure CLI
    if not check_azure_cli():
        print("\n❌ Cannot proceed without Azure CLI. Please install and login first.")
        return 1
    
    # Get service principal info
    sp_info = get_service_principal_info(client_id)
    if not sp_info:
        print("\n❌ Cannot proceed without service principal information.")
        return 1
    
    # Check permissions
    check_powerbi_permissions(client_id)
    
    # Ask user what they want to do
    print(f"\n🤔 What would you like to do?")
    print("1. Create a new client secret (Recommended)")
    print("2. Just test connection with existing setup")
    print("3. Show PowerBI admin configuration instructions")
    
    choice = input("\nEnter your choice (1-3): ").strip()
    
    if choice == "1":
        # Create new client secret
        client_secret = create_client_secret(client_id)
        if client_secret:
            # Test connection
            success = test_connection_with_secret(tenant_id, client_id, client_secret)
            if success:
                print(f"\n🎉 SUCCESS! Your PowerBI MCP server is working!")
                print(f"\n📝 Next steps:")
                print(f"1. Copy this configuration to Claude Desktop:")
                print(f"   File: C:\\Users\\{os.getenv('USERNAME', 'YOUR_USER')}\\AppData\\Roaming\\Claude\\claude_desktop_config.json")
                print(f"2. Use the configuration from: claude_desktop_config_docker.json")
                print(f"3. Start chatting with Claude about your PowerBI data!")
                return 0
            else:
                print(f"\n❌ Connection failed. Check the error messages above.")
                return 1
        else:
            return 1
            
    elif choice == "2":
        # Test with existing setup
        print("\n🧪 Testing with existing configuration...")
        result = subprocess.run([
            'docker', 'run', '--rm', 
            '--env-file', '.env.docker',
            'powerbi-mcp', 
            'python', 'test_docker_container.py'
        ], text=True)
        return result.returncode
        
    elif choice == "3":
        # Show instructions
        print(f"\n📋 PowerBI Admin Configuration Instructions:")
        print(f"=" * 50)
        print(f"1. Go to PowerBI Admin Portal: https://app.powerbi.com/admin-portal")
        print(f"2. Navigate to 'Tenant settings'")
        print(f"3. Enable these settings:")
        print(f"   - 'Allow service principals to use Power BI APIs'")
        print(f"   - 'Allow service principals to access read-only admin APIs'")
        print(f"   - 'Allow XMLA endpoints and Analyze in Excel with on-premises datasets'")
        print(f"4. In your workspace settings:")
        print(f"   - Add the service principal '{client_id}' as Admin or Member")
        print(f"5. Ensure Premium workspace or Premium Per User license")
        print(f"\nAfter configuration, run this script again to test the connection.")
        return 0
    
    else:
        print("❌ Invalid choice")
        return 1

if __name__ == "__main__":
    sys.exit(main())
