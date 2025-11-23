"""
Registration Handler - Manages citizen registration and progressive data collection
"""
import logging
from typing import Dict, Any, Optional, Tuple
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from integrations import SupabaseClient

logger = logging.getLogger(__name__)

class RegistrationHandler:
    """Handles citizen registration and progressive data collection"""
    
    def __init__(self, supabase_client: SupabaseClient):
        self.supabase = supabase_client
    
    async def handle_new_citizen(self, phone_number: str, push_name: Optional[str] = None) -> Dict[str, Any]:
        """
        Handle new citizen registration flow
        
        Args:
            phone_number: Citizen's phone number
            push_name: Name from WhatsApp push notification
            
        Returns:
            Registration result and welcome message data
        """
        try:
            # Create citizen with welcome points
            result = await self.supabase.upsert_citizen(
                phone_number=phone_number,
                name=push_name if push_name and push_name != "Unknown" else None,
                points_delta=50
            )
            
            # Save registration interaction
            await self.supabase.save_citizen_interaction(
                phone_number=phone_number,
                interaction_type="cadastro",
                content=f"Cadastro inicial - Nome: {result.get('name', 'Não informado')}",
                topic="cadastro_inicial",
                points_awarded=50
            )
            
            logger.info(f"Successfully registered new citizen: {phone_number}")
            
            return {
                "success": True,
                "is_new": True,
                "citizen_data": result,
                "welcome_message": self._build_welcome_message(result),
                "next_step": "ask_name" if not result.get("name") or result["name"] == "Não informado" else "ask_neighborhood"
            }
            
        except Exception as e:
            logger.error(f"Error handling new citizen registration: {e}")
            raise
    
    async def handle_name_collection(self, phone_number: str, name: str) -> Dict[str, Any]:
        """
        Handle name collection from citizen
        
        Args:
            phone_number: Citizen's phone number
            name: Citizen's provided name
            
        Returns:
            Name collection result
        """
        try:
            # Update citizen with name
            result = await self.supabase.upsert_citizen(
                phone_number=phone_number,
                name=name.strip()
            )
            
            logger.info(f"Collected name for {phone_number}: {name}")
            
            return {
                "success": True,
                "citizen_data": result,
                "response_message": f"Prazer, {name}! 🎯\n\nEm que bairro você mora?",
                "next_step": "ask_neighborhood"
            }
            
        except Exception as e:
            logger.error(f"Error collecting name for {phone_number}: {e}")
            raise
    
    async def handle_neighborhood_collection(self, phone_number: str, neighborhood: str) -> Dict[str, Any]:
        """
        Handle neighborhood collection from citizen
        
        Args:
            phone_number: Citizen's phone number
            neighborhood: Citizen's neighborhood
            
        Returns:
            Neighborhood collection result
        """
        try:
            # Update citizen with neighborhood
            result = await self.supabase.upsert_citizen(
                phone_number=phone_number,
                neighborhood=neighborhood.strip()
            )
            
            logger.info(f"Collected neighborhood for {phone_number}: {neighborhood}")
            
            response_message = f"""Ótimo! Agora posso te mostrar como as decisões públicas afetam o {neighborhood}.

Posso te ajudar a:
- Consultar leis e projetos em tramitação
- Dar sua opinião sobre propostas
- Enviar sugestões para melhorar o {neighborhood}
- Ver o ranking de participação da sua região

O que te interessa?"""
            
            return {
                "success": True,
                "citizen_data": result,
                "response_message": response_message,
                "next_step": "complete",
                "registration_complete": True
            }
            
        except Exception as e:
            logger.error(f"Error collecting neighborhood for {phone_number}: {e}")
            raise
    
    async def handle_email_collection(self, phone_number: str, email: str) -> Dict[str, Any]:
        """
        Handle email collection from citizen (optional)
        
        Args:
            phone_number: Citizen's phone number
            email: Citizen's email address
            
        Returns:
            Email collection result
        """
        try:
            # Validate email format (basic validation)
            if not self._is_valid_email(email):
                return {
                    "success": False,
                    "error": "Email inválido. Por favor, digite um email válido.",
                    "retry": True
                }
            
            # Update citizen with email
            result = await self.supabase.upsert_citizen(
                phone_number=phone_number,
                email=email.strip().lower()
            )
            
            logger.info(f"Collected email for {phone_number}: {email}")
            
            return {
                "success": True,
                "citizen_data": result,
                "response_message": "Email cadastrado! Você receberá atualizações sobre as propostas que te interessam. 📧",
                "next_step": "complete"
            }
            
        except Exception as e:
            logger.error(f"Error collecting email for {phone_number}: {e}")
            raise
    
    async def handle_data_update(self, phone_number: str, data_type: str, new_value: str) -> Dict[str, Any]:
        """
        Handle progressive data updates during conversation
        
        Args:
            phone_number: Citizen's phone number
            data_type: Type of data ('name', 'neighborhood', 'email')
            new_value: New value to update
            
        Returns:
            Data update result
        """
        try:
            update_params = {data_type: new_value.strip()}
            
            # Special handling for email
            if data_type == "email":
                if not self._is_valid_email(new_value):
                    return {"success": False, "error": "Email inválido"}
                update_params["email"] = new_value.strip().lower()
            
            # Update citizen data
            result = await self.supabase.upsert_citizen(
                phone_number=phone_number,
                **update_params
            )
            
            logger.info(f"Updated {data_type} for {phone_number}: {new_value}")
            
            # Build confirmation message
            confirmation_messages = {
                "name": f"Nome atualizado para {new_value}! 👤",
                "neighborhood": f"Entendi! Atualizei seu cadastro para o {new_value}. 🏘️",
                "email": f"Email atualizado! Você receberá notificações em {new_value}. 📧"
            }
            
            return {
                "success": True,
                "citizen_data": result,
                "response_message": confirmation_messages.get(data_type, "Dados atualizados!"),
                "silent_update": True  # This is a background update during conversation
            }
            
        except Exception as e:
            logger.error(f"Error updating {data_type} for {phone_number}: {e}")
            raise
    
    def identify_missing_data(self, citizen_data: Dict[str, Any]) -> Optional[str]:
        """
        Identify what data is missing from citizen profile
        
        Args:
            citizen_data: Current citizen data
            
        Returns:
            Next data to collect ('name', 'neighborhood', 'email') or None if complete
        """
        # Check for missing or placeholder data
        if not citizen_data.get("name") or citizen_data["name"] == "Não informado":
            return "name"
        
        if not citizen_data.get("neighborhood") or citizen_data["neighborhood"] == "Não informado":
            return "neighborhood"
        
        # Email is optional, so we don't force collection
        # if not citizen_data.get("email") or "@placeholder.com" in citizen_data.get("email", ""):
        #     return "email"
        
        return None
    
    def detect_data_mention(self, message: str) -> Tuple[Optional[str], Optional[str]]:
        """
        Detect if message contains personal data that should be collected
        
        Args:
            message: User message text
            
        Returns:
            Tuple of (data_type, extracted_value) or (None, None)
        """
        message_lower = message.lower()
        
        # Detect email mention
        import re
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        email_match = re.search(email_pattern, message)
        if email_match:
            return ("email", email_match.group())
        
        # Detect neighborhood mention patterns
        neighborhood_patterns = [
            r'moro no (.+?)(?:\.|$|,|\s+e\s+|\s+mas\s+)',
            r'sou do (.+?)(?:\.|$|,|\s+e\s+|\s+mas\s+)',
            r'vivo no (.+?)(?:\.|$|,|\s+e\s+|\s+mas\s+)',
            r'agora moro no (.+?)(?:\.|$|,|\s+e\s+|\s+mas\s+)',
            r'mudei para o (.+?)(?:\.|$|,|\s+e\s+|\s+mas\s+)'
        ]
        
        for pattern in neighborhood_patterns:
            match = re.search(pattern, message_lower)
            if match:
                neighborhood = match.group(1).strip()
                # Clean up common words
                neighborhood = re.sub(r'\s+(agora|hoje|atualmente)$', '', neighborhood)
                return ("neighborhood", neighborhood.title())
        
        # Detect name correction patterns
        name_patterns = [
            r'meu nome é (.+?)(?:\.|$|,|\s+e\s+|\s+mas\s+)',
            r'me chamo (.+?)(?:\.|$|,|\s+e\s+|\s+mas\s+)',
            r'sou (.+?)(?:\.|$|,|\s+e\s+|\s+mas\s+)',
            r'na verdade (?:meu nome é|me chamo|sou) (.+?)(?:\.|$|,|\s+e\s+|\s+mas\s+)'
        ]
        
        for pattern in name_patterns:
            match = re.search(pattern, message_lower)
            if match:
                name = match.group(1).strip()
                # Clean up and validate name
                if len(name) > 2 and not any(char.isdigit() for char in name):
                    return ("name", name.title())
        
        return (None, None)
    
    def _build_welcome_message(self, citizen_data: Dict[str, Any]) -> str:
        """Build welcome message for new citizen"""
        if citizen_data.get("name") and citizen_data["name"] != "Não informado":
            return f"""Prazer, {citizen_data['name']}! 🎯

Cadastro realizado! Você ganhou 50 pontos de boas-vindas.

Em que bairro você mora?"""
        else:
            return """Olá! 👋 Bem-vindo ao engajacidadao.ai!

Aqui você pode acompanhar leis, dar sua opinião sobre projetos e ver como as decisões públicas afetam seu bairro.

Para começarmos, qual seu nome?"""
    
    def _is_valid_email(self, email: str) -> bool:
        """Basic email validation"""
        import re
        email_pattern = r'^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}$'
        return bool(re.match(email_pattern, email.strip()))
