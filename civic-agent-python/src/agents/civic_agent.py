"""
Civic Agent - Main conversational agent for civic engagement
Orchestrates all citizen interactions for democratic participation
"""
import logging
from typing import Dict, Any, Optional, List
import asyncio
from datetime import datetime

# Import integrations
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from integrations import EvolutionAPIClient, SupabaseClient, OpenAIClient
from agents.handlers import RegistrationHandler, ConsultationHandler, VotingHandler

logger = logging.getLogger(__name__)

class CivicAgent:
    """
    Main Civic Agent for citizen engagement
    Manages democratic participation through conversational interface
    """
    
    def __init__(
        self,
        evolution_client: EvolutionAPIClient,
        supabase_client: SupabaseClient, 
        openai_client: OpenAIClient
    ):
        self.evolution = evolution_client
        self.supabase = supabase_client
        self.openai = openai_client
        
        # Initialize handlers
        self.registration_handler = RegistrationHandler(supabase_client)
        self.consultation_handler = ConsultationHandler(supabase_client)
        self.voting_handler = VotingHandler(supabase_client)
        
        # Conversation context storage
        self.conversation_contexts = {}
        
    async def process_webhook(self, webhook_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Main webhook processing entry point
        Process flow: validate → extract → process → respond
        
        Args:
            webhook_data: Raw webhook data from Evolution API
            
        Returns:
            Processing result
        """
        try:
            # Step 1: Validate webhook
            is_valid, error_msg = self.evolution.validate_webhook_data(webhook_data)
            if not is_valid:
                logger.info(f"Ignoring webhook: {error_msg}")
                return {"success": False, "reason": error_msg}
            
            # Step 2: Extract data from webhook
            phone_number = self.evolution.extract_phone_number(webhook_data)
            message_data = self.evolution.extract_message_content(webhook_data)
            
            if not phone_number:
                logger.error("Could not extract phone number from webhook")
                return {"success": False, "reason": "Invalid phone number"}
            
            # Step 3: Initialize citizen profile and tracking
            citizen_data = await self._execute_critical_sequence(phone_number)
            
            # Step 4: Process message content
            if message_data.get("has_media") and message_data.get("audio_id"):
                # Handle audio message with transcription
                text_content = await self._process_audio_message(message_data["audio_id"])
            else:
                # Handle text message
                text_content = message_data.get("text", "").strip()
            
            if not text_content:
                logger.warning(f"No text content to process for {phone_number}")
                return {"success": False, "reason": "No content to process"}
            
            # Step 5: Generate intelligent agent response
            response = await self._generate_agent_response(
                phone_number=phone_number,
                message_text=text_content,
                citizen_data=citizen_data,
                message_metadata=message_data
            )
            
            # Step 6: Send response via WhatsApp
            await self._send_response(phone_number, response)
            
            logger.info(f"Successfully processed message from {phone_number}")
            return {
                "success": True,
                "phone_number": phone_number,
                "response_sent": True,
                "citizen_data": citizen_data
            }
            
        except Exception as e:
            logger.error(f"Error processing webhook: {e}")
            # Send error message to user if we have phone number
            if 'phone_number' in locals():
                try:
                    await self._send_error_message(phone_number)
                except Exception:
                    pass  # Don't fail on error message send failure
            raise
    
    async def _execute_critical_sequence(self, phone_number: str) -> Dict[str, Any]:
        """
        Execute the critical initialization sequence (SILENT operations)
        Process: get_citizen_profile → update_last_interaction → setup
        
        Args:
            phone_number: Citizen's phone number
            
        Returns:
            Citizen profile data
        """
        try:
            # 1. Get citizen profile (SILENT operation)
            citizen_data = await self.supabase.get_citizen_profile(phone_number)
            
            # 2. Update last interaction (SILENT operation)
            await self.supabase.update_last_interaction(phone_number)
            
            logger.debug(f"Critical sequence completed for {phone_number}: exists={citizen_data['exists']}")
            return citizen_data
            
        except Exception as e:
            logger.error(f"Error in critical sequence for {phone_number}: {e}")
            raise
    
    async def _process_audio_message(self, audio_id: str) -> str:
        """
        Process audio message to text
        Flow: get_base64 → convert_to_file → transcribe_with_openai
        
        Args:
            audio_id: Message ID containing audio
            
        Returns:
            Transcribed text
        """
        try:
            # Get base64 from Evolution API
            base64_response = await self.evolution.get_base64_from_media(
                message_id=audio_id, 
                convert_to_mp4=False
            )
            
            if not base64_response or "base64" not in base64_response:
                logger.error(f"Failed to get base64 for audio {audio_id}")
                return ""
            
            # Transcribe using OpenAI
            transcribed_text = await self.openai.transcribe_audio_from_base64(
                base64_content=base64_response["base64"]
            )
            
            logger.info(f"Transcribed audio {audio_id}: {len(transcribed_text)} characters")
            return transcribed_text
            
        except Exception as e:
            logger.error(f"Error processing audio message {audio_id}: {e}")
            return ""  # Return empty string to continue flow
    
    async def _generate_agent_response(
        self, 
        phone_number: str, 
        message_text: str, 
        citizen_data: Dict[str, Any],
        message_metadata: Dict[str, Any]
    ) -> str:
        """
        Generate intelligent agent response based on message and citizen context
        Uses specialized handlers and LLM for personalized responses
        
        Args:
            phone_number: Citizen's phone number
            message_text: User message text
            citizen_data: Current citizen data
            message_metadata: Message metadata
            
        Returns:
            Agent response text
        """
        try:
            # Check if citizen needs registration/data collection
            missing_data = self.registration_handler.identify_missing_data(citizen_data)
            
            if missing_data or not citizen_data.get("exists"):
                return await self._handle_registration_flow(
                    phone_number, 
                    message_text, 
                    citizen_data, 
                    missing_data,
                    message_metadata
                )
            
            # Check for progressive data collection during conversation
            data_mention = self.registration_handler.detect_data_mention(message_text)
            if data_mention[0]:  # If data detected
                await self.registration_handler.handle_data_update(
                    phone_number, 
                    data_mention[0], 
                    data_mention[1]
                )
                # Continue with normal flow after silent update
            
            # Check for legislation consultation
            legislation_query = self.consultation_handler.detect_legislation_query(message_text)
            if legislation_query:
                return await self._handle_consultation_flow(
                    phone_number, 
                    legislation_query, 
                    citizen_data
                )
            
            # Check for voting intention
            vote_intention = self.voting_handler.detect_vote_intention(message_text)
            if vote_intention:
                return await self._handle_voting_flow(
                    phone_number, 
                    vote_intention, 
                    citizen_data
                )
            
            # Default: General conversation with LLM
            return await self._handle_general_conversation(
                phone_number, 
                message_text, 
                citizen_data
            )
            
        except Exception as e:
            logger.error(f"Error generating agent response: {e}")
            raise
    
    async def _handle_registration_flow(
        self, 
        phone_number: str, 
        message_text: str, 
        citizen_data: Dict[str, Any], 
        missing_data: Optional[str],
        message_metadata: Dict[str, Any]
    ) -> str:
        """Handle registration and progressive data collection"""
        try:
            # New citizen registration
            if not citizen_data.get("exists"):
                push_name = message_metadata.get("push_name")
                result = await self.registration_handler.handle_new_citizen(
                    phone_number, 
                    push_name
                )
                return result["welcome_message"]
            
            # Progressive data collection
            elif missing_data == "name":
                # Expecting name input
                if len(message_text.strip()) > 1 and not any(char.isdigit() for char in message_text):
                    result = await self.registration_handler.handle_name_collection(
                        phone_number, 
                        message_text.strip()
                    )
                    return result["response_message"]
                else:
                    return "Por favor, me diga seu nome para prosseguirmos. 😊"
            
            elif missing_data == "neighborhood":
                # Expecting neighborhood input
                if len(message_text.strip()) > 1:
                    result = await self.registration_handler.handle_neighborhood_collection(
                        phone_number, 
                        message_text.strip()
                    )
                    return result["response_message"]
                else:
                    return "Por favor, me diga em que bairro você mora. 🏘️"
            
            # Fallback
            return "Vamos completar seu cadastro para te atender melhor! Qual seu nome?"
            
        except Exception as e:
            logger.error(f"Error in registration flow: {e}")
            raise
    
    async def _handle_consultation_flow(
        self, 
        phone_number: str, 
        legislation_query: Dict[str, Any], 
        citizen_data: Dict[str, Any]
    ) -> str:
        """Handle legislation consultation"""
        try:
            result = await self.consultation_handler.handle_legislation_search(
                phone_number=phone_number,
                query=legislation_query["query"],
                citizen_data=citizen_data,
                category=legislation_query.get("category")
            )
            
            if result["success"]:
                # Store legislation context for potential voting
                self._store_conversation_context(phone_number, {
                    "type": "legislation_results",
                    "legislation_list": result.get("legislation_results", []),
                    "last_query": legislation_query["query"]
                })
                
                response = result["response_message"]
                if result.get("call_to_action"):
                    response += "\n\n" + result["call_to_action"]
                
                return response
            else:
                return result["response_message"]
                
        except Exception as e:
            logger.error(f"Error in consultation flow: {e}")
            raise
    
    async def _handle_voting_flow(
        self, 
        phone_number: str, 
        vote_intention: Dict[str, str], 
        citizen_data: Dict[str, Any]
    ) -> str:
        """Handle voting on legislation"""
        try:
            # Get legislation context from conversation
            context = self._get_conversation_context(phone_number)
            legislation_context = None
            
            if context and context.get("type") == "legislation_results":
                # Use first legislation from recent search
                legislation_list = context.get("legislation_list", [])
                if legislation_list:
                    legislation_context = legislation_list[0]
            
            # Extract comment if present
            comment = self.voting_handler.extract_vote_comment(
                vote_intention["original_text"], 
                vote_intention["vote_choice"]
            )
            
            result = await self.voting_handler.handle_vote(
                phone_number=phone_number,
                vote_choice=vote_intention["vote_choice"],
                legislation_context=legislation_context,
                comment=comment,
                citizen_data=citizen_data
            )
            
            if result["success"]:
                # Clear legislation context after voting
                self._clear_conversation_context(phone_number)
                return result["response_message"]
            else:
                return result.get("error", "Não foi possível registrar seu voto. Tente novamente.")
                
        except Exception as e:
            logger.error(f"Error in voting flow: {e}")
            raise
    
    async def _handle_general_conversation(
        self, 
        phone_number: str, 
        message_text: str, 
        citizen_data: Dict[str, Any]
    ) -> str:
        """Handle general conversation using LLM"""
        try:
            # Build system message with citizen context
            system_message = self.openai.build_civic_system_message(citizen_data)
            
            # Get conversation history (simplified - would use proper memory in production)
            messages = [
                {"role": "user", "content": message_text}
            ]
            
            # Generate response
            response = await self.openai.chat_completion(
                messages=messages,
                system_message=system_message,
                temperature=0.7,
                max_tokens=1000
            )
            
            # Ensure response follows restrictions (max 3 paragraphs, etc.)
            formatted_response = self._format_response(response, citizen_data)
            
            return formatted_response
            
        except Exception as e:
            logger.error(f"Error in general conversation: {e}")
            raise
    
    async def _send_response(self, phone_number: str, response_text: str) -> None:
        """
        Send response via Evolution API
        Handles message splitting and delivery
        """
        try:
            # Split response if too long for WhatsApp limits
            response_parts = self._split_response_if_needed(response_text)
            
            if len(response_parts) == 1:
                # Single message
                await self.evolution.send_message(phone_number, response_parts[0])
            else:
                # Multiple messages
                await self.evolution.send_multiple_messages(phone_number, response_parts)
            
            logger.info(f"Response sent to {phone_number}: {len(response_parts)} message(s)")
            
        except Exception as e:
            logger.error(f"Error sending response to {phone_number}: {e}")
            raise
    
    async def _send_error_message(self, phone_number: str) -> None:
        """Send generic error message to user"""
        error_message = """Ops! Ocorreu um erro temporário. 🤖

Por favor, tente novamente em alguns instantes. Se o problema persistir, entre em contato com o suporte.

Obrigado pela compreensão! 😊"""
        
        try:
            await self.evolution.send_message(phone_number, error_message)
        except Exception as e:
            logger.error(f"Failed to send error message to {phone_number}: {e}")
    
    def _store_conversation_context(self, phone_number: str, context: Dict[str, Any]) -> None:
        """Store conversation context for citizen"""
        self.conversation_contexts[phone_number] = {
            **context,
            "timestamp": datetime.utcnow().isoformat()
        }
    
    def _get_conversation_context(self, phone_number: str) -> Optional[Dict[str, Any]]:
        """Get conversation context for citizen"""
        return self.conversation_contexts.get(phone_number)
    
    def _clear_conversation_context(self, phone_number: str) -> None:
        """Clear conversation context for citizen"""
        self.conversation_contexts.pop(phone_number, None)
    
    def _format_response(self, response_text: str, citizen_data: Dict[str, Any]) -> str:
        """Format response to follow civic engagement guidelines"""
        # Remove technical details and format properly
        lines = response_text.strip().split('\n')
        formatted_lines = []
        paragraph_count = 0
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
                
            # Skip technical details to maintain citizen-friendly language
            if any(tech_word in line.lower() for tech_word in ['function', 'tool', 'api', 'database', 'system']):
                continue
            
            formatted_lines.append(line)
            
            # Count paragraphs (assume empty line separates paragraphs)
            if line and paragraph_count < 3:
                paragraph_count += 1
        
        # Limit to max 3 paragraphs
        if len(formatted_lines) > 3:
            formatted_lines = formatted_lines[:3]
            formatted_lines.append("\nPosso te ajudar com mais alguma coisa?")
        
        return '\n'.join(formatted_lines)
    
    def _split_response_if_needed(self, response_text: str) -> List[str]:
        """Split response into multiple messages if too long"""
        MAX_MESSAGE_LENGTH = 4000  # WhatsApp practical limit
        
        if len(response_text) <= MAX_MESSAGE_LENGTH:
            return [response_text]
        
        # Split by sentences to maintain readability
        sentences = response_text.split('.')
        parts = []
        current_part = ""
        
        for sentence in sentences:
            if len(current_part + sentence + '.') <= MAX_MESSAGE_LENGTH:
                current_part += sentence + '.'
            else:
                if current_part:
                    parts.append(current_part.strip())
                current_part = sentence + '.'
        
        if current_part:
            parts.append(current_part.strip())
        
        return parts if parts else [response_text[:MAX_MESSAGE_LENGTH]]
