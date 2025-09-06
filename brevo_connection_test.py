#!/usr/bin/env python3
"""
Brevo Connection Test Script
Debug Brevo API connection issues
"""

import os
import sys
import asyncio
from pathlib import Path

# Add backend directory to path
backend_dir = Path(__file__).parent / 'backend'
sys.path.append(str(backend_dir))

import sib_api_v3_sdk
from dotenv import load_dotenv

# Load environment variables
load_dotenv(backend_dir / '.env')

async def test_brevo_connection():
    """Test Brevo API connection and debug issues"""
    
    print("🔄 Testing Brevo Connection...")
    print("=" * 50)
    
    # Check environment variables
    brevo_api_key = os.environ.get('BREVO_API_KEY', '')
    brevo_from_email = os.environ.get('BREVO_FROM_EMAIL', '')
    brevo_from_name = os.environ.get('BREVO_FROM_NAME', 'TaskFlow Pro')
    
    print(f"📧 From Email: {brevo_from_email}")
    print(f"👤 From Name: {brevo_from_name}")
    print(f"🔑 API Key Present: {'Yes' if brevo_api_key else 'No'}")
    print(f"🔑 API Key Length: {len(brevo_api_key) if brevo_api_key else 0}")
    print(f"🔑 API Key Prefix: {brevo_api_key[:20]}..." if len(brevo_api_key) > 20 else f"🔑 API Key: {brevo_api_key}")
    
    if not brevo_api_key:
        print("❌ ERROR: BREVO_API_KEY not found in environment variables")
        return False
    
    if not brevo_from_email:
        print("❌ ERROR: BREVO_FROM_EMAIL not found in environment variables")
        return False
    
    print("\n🔄 Testing Brevo SDK Initialization...")
    
    try:
        # Initialize Brevo configuration
        configuration = sib_api_v3_sdk.Configuration()
        configuration.api_key['api-key'] = brevo_api_key
        
        # Create API client
        api_client = sib_api_v3_sdk.ApiClient(configuration)
        
        # Create TransactionalEmailsApi instance
        transactional_emails_api = sib_api_v3_sdk.TransactionalEmailsApi(api_client)
        
        print("✅ Brevo SDK initialized successfully")
        
        # Test connection using AccountApi
        print("\n🔄 Testing Account API connection...")
        account_api = sib_api_v3_sdk.AccountApi(api_client)
        
        try:
            account_info = account_api.get_account()
            print("✅ Account API connection successful")
            print(f"📧 Account Email: {account_info.email}")
            print(f"👤 Company Name: {account_info.company_name}")
            print(f"📊 Plan Type: {account_info.plan[0].type if account_info.plan else 'Unknown'}")
            return True
            
        except sib_api_v3_sdk.rest.ApiException as api_error:
            print(f"❌ Account API Error: Status {api_error.status}")
            print(f"❌ Error Body: {api_error.body}")
            print(f"❌ Error Headers: {api_error.headers}")
            
            if api_error.status == 401:
                print("🔍 DIAGNOSIS: Invalid API key - check if the key is correct")
            elif api_error.status == 403:
                print("🔍 DIAGNOSIS: API key lacks permissions - check account settings")
            elif api_error.status == 429:
                print("🔍 DIAGNOSIS: Rate limit exceeded - wait and try again")
            else:
                print(f"🔍 DIAGNOSIS: Unknown API error - status {api_error.status}")
            
            return False
            
        except Exception as e:
            print(f"❌ Unexpected error during account API test: {str(e)}")
            return False
    
    except Exception as e:
        print(f"❌ SDK initialization error: {str(e)}")
        return False

async def test_email_sending():
    """Test sending a simple email via Brevo"""
    
    print("\n🔄 Testing Email Sending...")
    
    brevo_api_key = os.environ.get('BREVO_API_KEY', '')
    brevo_from_email = os.environ.get('BREVO_FROM_EMAIL', '')
    brevo_from_name = os.environ.get('BREVO_FROM_NAME', 'TaskFlow Pro')
    
    if not brevo_api_key or not brevo_from_email:
        print("❌ Cannot test email sending - missing API key or from email")
        return False
    
    try:
        configuration = sib_api_v3_sdk.Configuration()
        configuration.api_key['api-key'] = brevo_api_key
        api_client = sib_api_v3_sdk.ApiClient(configuration)
        api_instance = sib_api_v3_sdk.TransactionalEmailsApi(api_client)
        
        # Create test email
        send_smtp_email = sib_api_v3_sdk.SendSmtpEmail(
            to=[{"email": "admin@taskflowpro.com", "name": "TaskFlow Pro Admin"}],
            sender={"email": brevo_from_email, "name": brevo_from_name},
            subject="Brevo Connection Test - TaskFlow Pro",
            html_content="""
            <html>
            <body>
                <h2>🎉 Brevo Connection Test Successful!</h2>
                <p>This email confirms that Brevo integration is working correctly in TaskFlow Pro.</p>
                <p><strong>Test Details:</strong></p>
                <ul>
                    <li>✅ API Key Authentication: Working</li>
                    <li>✅ Email Sending: Functional</li>
                    <li>✅ HTML Content: Supported</li>
                </ul>
                <p>Your email notification system is ready! 🚀</p>
                <br>
                <p style="color: #666; font-size: 12px;">
                    Sent from TaskFlow Pro - Brevo Integration Test
                </p>
            </body>
            </html>
            """,
            tags=["test", "brevo", "taskflow"]
        )
        
        # Send the email
        response = api_instance.send_transac_email(send_smtp_email)
        
        print("✅ Test email sent successfully!")
        print(f"📧 Message ID: {response.message_id if hasattr(response, 'message_id') else 'N/A'}")
        
        return True
        
    except sib_api_v3_sdk.rest.ApiException as api_error:
        print(f"❌ Email sending failed: Status {api_error.status}")
        print(f"❌ Error: {api_error.body}")
        return False
        
    except Exception as e:
        print(f"❌ Email sending error: {str(e)}")
        return False

async def main():
    """Main test function"""
    print("🚀 Brevo Connection Diagnostic Tool")
    print("=" * 50)
    
    # Test connection first
    connection_success = await test_brevo_connection()
    
    if connection_success:
        print("\n" + "=" * 50)
        # If connection works, test email sending
        email_success = await test_email_sending()
        
        if email_success:
            print("\n🎉 ALL TESTS PASSED!")
            print("✅ Brevo integration is fully functional")
        else:
            print("\n⚠️ Connection works but email sending failed")
            print("🔍 Check your from email address and account permissions")
    else:
        print("\n❌ Connection test failed")
        print("🔍 Please check your API key and account settings")
        print("\n💡 Troubleshooting Tips:")
        print("1. Verify API key from https://app.brevo.com/settings/keys/api")
        print("2. Ensure API key has 'Send emails' permission")
        print("3. Verify sender email is added and verified in Brevo account")
        print("4. Check if account has sufficient email credits")

if __name__ == "__main__":
    asyncio.run(main())