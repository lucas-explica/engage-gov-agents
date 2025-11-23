"""
Test script to validate the Civic Agent functionality
Run this after setting up the environment to ensure everything works
"""
import asyncio
import sys
import os
import json
from typing import Dict, Any

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from config import settings
from integrations import EvolutionAPIClient, SupabaseClient, OpenAIClient
from agents import CivicAgent

async def test_integrations():
    """Test all integrations individually"""
    print("🧪 Testing Civic Agent Integrations...")
    
    # Test Evolution API Client
    print("\n📱 Testing Evolution API Client...")
    try:
        evolution = EvolutionAPIClient(
            base_url=settings.evolution_api_url,
            api_key=settings.evolution_api_key,
            instance_name=settings.evolution_instance_name
        )
        
        # Test phone number extraction
        test_webhook = {
            "body": {
                "data": {
                    "key": {"remoteJid": "5511999999999@s.whatsapp.net"},
                    "messageType": "conversation",
                    "message": {"conversation": "test message"},
                    "status": "RECEIVED"
                }
            }
        }
        
        phone = evolution.extract_phone_number(test_webhook)
        message_data = evolution.extract_message_content(test_webhook)
        is_valid, _ = evolution.validate_webhook_data(test_webhook)
        
        assert phone == "5511999999999", f"Expected phone 5511999999999, got {phone}"
        assert message_data["text"] == "test message", f"Expected 'test message', got {message_data['text']}"
        assert is_valid == True, "Webhook should be valid"
        
        print("✅ Evolution API Client: OK")
        
    except Exception as e:
        print(f"❌ Evolution API Client: {e}")
        return False
    
    # Test Supabase Client
    print("\n💾 Testing Supabase Client...")
    try:
        supabase = SupabaseClient(
            url=settings.supabase_url,
            key=settings.supabase_key
        )
        
        # Test citizen profile (should not fail even if table doesn't exist)
        test_phone = "5511999999999"
        profile = await supabase.get_citizen_profile(test_phone)
        
        assert isinstance(profile, dict), "Profile should be a dictionary"
        assert "exists" in profile, "Profile should have 'exists' field"
        
        print("✅ Supabase Client: OK")
        
    except Exception as e:
        print(f"❌ Supabase Client: {e}")
        return False
    
    # Test OpenAI Client
    print("\n🤖 Testing OpenAI Client...")
    try:
        openai_client = OpenAIClient(
            api_key=settings.openai_api_key,
            model=settings.openai_model
        )
        
        # Test system message generation
        test_citizen_data = {
            "phone": "5511999999999",
            "name": "Test User",
            "neighborhood": "Test Neighborhood",
            "total_points": 100,
            "exists": True
        }
        
        system_message = openai_client.build_civic_system_message(test_citizen_data)
        assert len(system_message) > 100, "System message should be substantial"
        assert "Test User" in system_message, "System message should contain citizen name"
        
        print("✅ OpenAI Client: OK")
        
    except Exception as e:
        print(f"❌ OpenAI Client: {e}")
        return False
    
    return True

async def test_civic_agent():
    """Test the main Civic Agent"""
    print("\n🎯 Testing Civic Agent...")
    
    try:
        # Initialize clients
        evolution = EvolutionAPIClient(
            base_url=settings.evolution_api_url,
            api_key=settings.evolution_api_key,
            instance_name=settings.evolution_instance_name
        )
        
        supabase = SupabaseClient(
            url=settings.supabase_url,
            key=settings.supabase_key
        )
        
        openai_client = OpenAIClient(
            api_key=settings.openai_api_key,
            model=settings.openai_model
        )
        
        # Initialize agent
        agent = CivicAgent(
            evolution_client=evolution,
            supabase_client=supabase,
            openai_client=openai_client
        )
        
        # Test webhook processing (without actually sending messages)
        test_webhook = {
            "body": {
                "data": {
                    "key": {
                        "remoteJid": "5511999999999@s.whatsapp.net",
                        "id": "test_message_id"
                    },
                    "messageType": "conversation",
                    "pushName": "Test User",
                    "message": {"conversation": "Olá, quero saber sobre transporte"},
                    "status": "RECEIVED",
                    "messageTimestamp": 1700000000
                }
            }
        }
        
        # Test validation
        is_valid, _ = evolution.validate_webhook_data(test_webhook)
        assert is_valid, "Test webhook should be valid"
        
        # Test data extraction
        phone = evolution.extract_phone_number(test_webhook)
        assert phone == "5511999999999", "Phone extraction failed"
        
        print("✅ Civic Agent: Initialization and basic tests OK")
        
        # Test handlers
        print("\n🔧 Testing Handlers...")
        
        # Test registration handler
        reg_handler = agent.registration_handler
        missing_data = reg_handler.identify_missing_data({"exists": False})
        assert missing_data == "name", "Should identify missing name for new user"
        
        # Test data detection
        data_type, value = reg_handler.detect_data_mention("Meu email é test@example.com")
        assert data_type == "email", f"Should detect email, got {data_type}"
        assert value == "test@example.com", f"Should extract email correctly, got {value}"
        
        # Test consultation handler
        consult_handler = agent.consultation_handler
        query_data = consult_handler.detect_legislation_query("quero saber sobre transporte")
        assert query_data is not None, "Should detect legislation query"
        assert "transporte" in query_data["query"], "Should detect transport topic"
        
        # Test voting handler
        vote_handler = agent.voting_handler
        vote_data = vote_handler.detect_vote_intention("sou a favor")
        assert vote_data is not None, "Should detect vote intention"
        assert vote_data["vote_choice"] == "favor", "Should detect positive vote"
        
        print("✅ Handlers: All tests passed")
        
        return True
        
    except Exception as e:
        print(f"❌ Civic Agent: {e}")
        return False

async def test_environment():
    """Test environment configuration"""
    print("⚙️  Testing Environment Configuration...")
    
    required_vars = [
        "EVOLUTION_API_URL",
        "EVOLUTION_API_KEY", 
        "EVOLUTION_INSTANCE_NAME",
        "SUPABASE_URL",
        "SUPABASE_KEY",
        "OPENAI_API_KEY"
    ]
    
    missing_vars = []
    for var in required_vars:
        if not getattr(settings, var.lower(), None):
            missing_vars.append(var)
    
    if missing_vars:
        print(f"❌ Missing required environment variables: {', '.join(missing_vars)}")
        return False
    
    print("✅ Environment Configuration: All required variables present")
    return True

async def main():
    """Run all tests"""
    print("🚀 Starting Civic Agent Tests...\n")
    
    # Test environment
    env_ok = await test_environment()
    if not env_ok:
        print("\n❌ Environment tests failed. Please check your .env file.")
        return 1
    
    # Test integrations
    integrations_ok = await test_integrations()
    if not integrations_ok:
        print("\n❌ Integration tests failed. Please check your API credentials.")
        return 1
    
    # Test agent
    agent_ok = await test_civic_agent()
    if not agent_ok:
        print("\n❌ Agent tests failed.")
        return 1
    
    print("\n🎉 All tests passed! Your Civic Agent is ready to use.")
    print("\nNext steps:")
    print("1. Configure your Evolution API webhook to point to: http://your-domain/webhook/evolution")
    print("2. Start the application with: python src/app.py")
    print("3. Test with a real WhatsApp message")
    
    return 0

if __name__ == "__main__":
    try:
        exit_code = asyncio.run(main())
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n\n⏹️  Tests interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n💥 Unexpected error: {e}")
        sys.exit(1)
