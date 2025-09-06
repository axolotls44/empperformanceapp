#!/usr/bin/env python3
"""
Brevo Setup Helper
Interactive script to configure Brevo credentials
"""

import os
import sys
from pathlib import Path

def setup_brevo_credentials():
    """Interactive setup for Brevo credentials"""
    
    print("🚀 Brevo Email Service Setup")
    print("=" * 40)
    
    print("\n📋 What you need:")
    print("1. Brevo API Key (from https://app.brevo.com/settings/keys/api)")
    print("2. Verified sender email address")
    print("3. Sender name (optional)")
    
    print("\n🔗 Quick Links:")
    print("• Get API Key: https://app.brevo.com/settings/keys/api")
    print("• Verify Senders: https://app.brevo.com/senders/domain")
    
    print("\n" + "=" * 40)
    
    # Get user input
    api_key = input("🔑 Enter your Brevo API Key (xkeysib-...): ").strip()
    
    if not api_key:
        print("❌ API Key is required")
        return False
    
    if not api_key.startswith('xkeysib-'):
        print("⚠️  Warning: Brevo API keys typically start with 'xkeysib-'")
    
    from_email = input("📧 Enter your verified sender email: ").strip()
    
    if not from_email:
        print("❌ Sender email is required")
        return False
    
    from_name = input("👤 Enter sender name (default: TaskFlow Pro): ").strip()
    if not from_name:
        from_name = "TaskFlow Pro"
    
    # Confirm configuration
    print("\n📋 Configuration Summary:")
    print(f"🔑 API Key: {api_key[:20]}...")
    print(f"📧 From Email: {from_email}")
    print(f"👤 From Name: {from_name}")
    
    confirm = input("\n✅ Configure Brevo with these settings? (y/n): ").strip().lower()
    
    if confirm != 'y':
        print("❌ Setup cancelled")
        return False
    
    # Update environment file
    env_file = Path(__file__).parent / 'backend' / '.env'
    
    try:
        # Read current env file
        with open(env_file, 'r') as f:
            lines = f.readlines()
        
        # Update Brevo settings
        new_lines = []
        brevo_keys_updated = set()
        
        for line in lines:
            if line.startswith('BREVO_API_KEY='):
                new_lines.append(f'BREVO_API_KEY="{api_key}"\n')
                brevo_keys_updated.add('BREVO_API_KEY')
            elif line.startswith('BREVO_FROM_EMAIL='):
                new_lines.append(f'BREVO_FROM_EMAIL="{from_email}"\n')
                brevo_keys_updated.add('BREVO_FROM_EMAIL')
            elif line.startswith('BREVO_FROM_NAME='):
                new_lines.append(f'BREVO_FROM_NAME="{from_name}"\n')
                brevo_keys_updated.add('BREVO_FROM_NAME')
            elif line.startswith('EMAIL_SERVICE_PROVIDER='):
                new_lines.append('EMAIL_SERVICE_PROVIDER="brevo"\n')
                brevo_keys_updated.add('EMAIL_SERVICE_PROVIDER')
            else:
                new_lines.append(line)
        
        # Add missing keys if not found
        if 'BREVO_API_KEY' not in brevo_keys_updated:
            new_lines.append(f'BREVO_API_KEY="{api_key}"\n')
        if 'BREVO_FROM_EMAIL' not in brevo_keys_updated:
            new_lines.append(f'BREVO_FROM_EMAIL="{from_email}"\n')
        if 'BREVO_FROM_NAME' not in brevo_keys_updated:
            new_lines.append(f'BREVO_FROM_NAME="{from_name}"\n')
        
        # Write updated file
        with open(env_file, 'w') as f:
            f.writelines(new_lines)
        
        print("\n✅ Environment file updated successfully!")
        print("🔄 Please restart the backend service for changes to take effect")
        print("\n🧪 Next steps:")
        print("1. Restart backend: sudo supervisorctl restart backend")
        print("2. Test connection in Settings page")
        print("3. Send test notification to verify functionality")
        
        return True
        
    except Exception as e:
        print(f"❌ Error updating environment file: {str(e)}")
        return False

def show_current_config():
    """Show current Brevo configuration"""
    
    env_file = Path(__file__).parent / 'backend' / '.env'
    
    print("🔍 Current Brevo Configuration:")
    print("=" * 35)
    
    try:
        with open(env_file, 'r') as f:
            lines = f.readlines()
        
        brevo_config = {}
        for line in lines:
            if line.startswith('BREVO_API_KEY='):
                key = line.split('=', 1)[1].strip().strip('"')
                brevo_config['API_KEY'] = f"{key[:15]}..." if len(key) > 15 else key
            elif line.startswith('BREVO_FROM_EMAIL='):
                brevo_config['FROM_EMAIL'] = line.split('=', 1)[1].strip().strip('"')
            elif line.startswith('BREVO_FROM_NAME='):
                brevo_config['FROM_NAME'] = line.split('=', 1)[1].strip().strip('"')
            elif line.startswith('EMAIL_SERVICE_PROVIDER='):
                brevo_config['PROVIDER'] = line.split('=', 1)[1].strip().strip('"')
        
        for key, value in brevo_config.items():
            status = "✅" if value else "❌"
            print(f"{status} {key}: {value or 'Not configured'}")
        
        if not any(brevo_config.values()):
            print("❌ Brevo is not configured")
        elif all(brevo_config.get(k) for k in ['API_KEY', 'FROM_EMAIL']):
            print("\n✅ Brevo appears to be configured correctly")
        else:
            print("\n⚠️ Brevo configuration is incomplete")
            
    except Exception as e:
        print(f"❌ Error reading configuration: {str(e)}")

def main():
    """Main function"""
    
    print("🚀 Brevo Configuration Manager")
    print("=" * 35)
    
    while True:
        print("\n📋 Options:")
        print("1. 📊 Show current configuration")
        print("2. ⚙️ Setup Brevo credentials")  
        print("3. ❌ Exit")
        
        choice = input("\nSelect option (1-3): ").strip()
        
        if choice == '1':
            show_current_config()
        elif choice == '2':
            setup_brevo_credentials()
        elif choice == '3':
            print("👋 Goodbye!")
            break
        else:
            print("❌ Invalid option")

if __name__ == "__main__":
    main()