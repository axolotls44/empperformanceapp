#!/usr/bin/env python3
"""
Test Emergent LLM Key Functionality
"""

import aiohttp
import asyncio
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv('/app/backend/.env')
EMERGENT_LLM_KEY = os.getenv('EMERGENT_LLM_KEY')

async def test_emergent_key():
    """Test if the Emergent LLM key works with OpenAI API"""
    
    if not EMERGENT_LLM_KEY:
        print("❌ No Emergent LLM key found")
        return False
        
    print(f"🔑 Testing Emergent LLM key: {EMERGENT_LLM_KEY[:15]}...")
    
    headers = {
        "Authorization": f"Bearer {EMERGENT_LLM_KEY}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": "gpt-4",
        "messages": [
            {
                "role": "system", 
                "content": "You are a helpful assistant. Respond with just 'Hello from TaskFlow Pro!'"
            },
            {
                "role": "user", 
                "content": "Say hello"
            }
        ],
        "max_tokens": 50,
        "temperature": 0.1
    }
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                "https://api.openai.com/v1/chat/completions",
                headers=headers,
                json=payload,
                timeout=aiohttp.ClientTimeout(total=30)
            ) as response:
                print(f"📡 Response status: {response.status}")
                
                if response.status == 200:
                    data = await response.json()
                    print("✅ Emergent LLM key is working!")
                    print(f"📝 Response: {data.get('choices', [{}])[0].get('message', {}).get('content', 'No content')}")
                    return True
                else:
                    error_text = await response.text()
                    print(f"❌ API call failed: {response.status}")
                    print(f"📄 Error details: {error_text}")
                    return False
                    
    except Exception as e:
        print(f"❌ Error testing Emergent LLM key: {e}")
        return False

if __name__ == "__main__":
    result = asyncio.run(test_emergent_key())
    print(f"\n🎯 Result: {'SUCCESS' if result else 'FAILED'}")