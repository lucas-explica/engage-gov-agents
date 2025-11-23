"""
Voting Handler - Manages citizen voting on legislation
"""
import logging
from typing import Dict, Any, Optional
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from integrations import SupabaseClient

logger = logging.getLogger(__name__)

class VotingHandler:
    """Handles citizen voting operations on legislation"""
    
    def __init__(self, supabase_client: SupabaseClient):
        self.supabase = supabase_client
    
    async def handle_vote(
        self, 
        phone_number: str, 
        vote_choice: str, 
        legislation_id: Optional[int] = None,
        legislation_context: Optional[Dict[str, Any]] = None,
        comment: Optional[str] = None,
        citizen_data: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Handle citizen vote on legislation
        
        Args:
            phone_number: Citizen's phone number
            vote_choice: Vote choice ('favor', 'contra', 'neutro')
            legislation_id: ID of legislation being voted on
            legislation_context: Current legislation context
            comment: Optional vote comment
            citizen_data: Current citizen data
            
        Returns:
            Vote registration result
        """
        try:
            # Validate vote choice
            valid_choices = ['favor', 'contra', 'neutro']
            if vote_choice not in valid_choices:
                return {
                    "success": False,
                    "error": "Opção de voto inválida. Use 'favor', 'contra' ou 'neutro'."
                }
            
            # If no legislation_id provided, try to get from context
            if not legislation_id and legislation_context:
                legislation_id = legislation_context.get("Id")
            
            if not legislation_id:
                return {
                    "success": False,
                    "error": "Não foi possível identificar a proposta para votação."
                }
            
            # Register vote in database
            vote_result = await self.supabase.register_citizen_vote(
                phone_number=phone_number,
                legislation_id=legislation_id,
                vote=vote_choice,
                comment=comment
            )
            
            # Award voting points
            await self._award_voting_points(phone_number, vote_choice, legislation_context)
            
            # Get updated citizen data for points display
            updated_citizen = await self.supabase.get_citizen_profile(phone_number)
            
            # Build response message
            response_message = await self._build_vote_response(
                vote_choice, 
                legislation_context, 
                updated_citizen,
                citizen_data
            )
            
            logger.info(f"Vote registered for {phone_number}: {vote_choice} on legislation {legislation_id}")
            
            return {
                "success": True,
                "vote_result": vote_result,
                "response_message": response_message,
                "points_awarded": 10,
                "updated_citizen": updated_citizen
            }
            
        except Exception as e:
            logger.error(f"Error handling vote: {e}")
            raise
    
    async def _award_voting_points(
        self, 
        phone_number: str, 
        vote_choice: str, 
        legislation_context: Optional[Dict[str, Any]]
    ) -> None:
        """Award points for voting activity"""
        try:
            legislation_title = "proposta"
            if legislation_context:
                legislation_title = legislation_context.get("Title", "proposta")
            
            # Save interaction
            await self.supabase.save_citizen_interaction(
                phone_number=phone_number,
                interaction_type="voto",
                content=f"Votou {vote_choice} na {legislation_title}",
                topic=legislation_context.get("Category", "geral") if legislation_context else "geral",
                points_awarded=10,
                metadata={
                    "vote": vote_choice,
                    "legislation_id": legislation_context.get("Id") if legislation_context else None
                }
            )
            
            # Add points to citizen
            await self.supabase.upsert_citizen(
                phone_number=phone_number,
                points_delta=10
            )
            
        except Exception as e:
            logger.error(f"Error awarding voting points: {e}")
            # Don't raise exception to not block main flow
    
    async def _build_vote_response(
        self, 
        vote_choice: str, 
        legislation_context: Optional[Dict[str, Any]], 
        updated_citizen: Dict[str, Any],
        original_citizen: Optional[Dict[str, Any]]
    ) -> str:
        """Build response message for successful vote"""
        
        # Vote confirmation
        vote_translations = {
            "favor": "a favor",
            "contra": "contra", 
            "neutro": "neutro"
        }
        
        vote_text = vote_translations.get(vote_choice, vote_choice)
        
        response_parts = ["Sua opinião foi registrada! ✅\n"]
        
        # Points and level update
        total_points = updated_citizen.get("total_points", 0)
        level = self._calculate_level(total_points)
        
        response_parts.append(f"+10 pontos pela participação! 🎯")
        response_parts.append(f"Total agora: {total_points} pontos")
        
        # Check for level up
        if original_citizen:
            old_level = self._calculate_level(original_citizen.get("total_points", 0))
            if level != old_level:
                response_parts.append(f"\n🎉 **PARABÉNS!** Você subiu para o nível {level}!")
        
        response_parts.append(f"\nSeu voto '{vote_text}' será encaminhado aos vereadores responsáveis. Toda voz conta!")
        response_parts.append("\nQuer ver outras propostas ou enviar uma sugestão?")
        
        return "\n".join(response_parts)
    
    def detect_vote_intention(self, message: str) -> Optional[Dict[str, str]]:
        """
        Detect if message contains voting intention
        
        Args:
            message: User message text
            
        Returns:
            Vote details or None if no voting intention detected
        """
        message_lower = message.lower().strip()
        
        # Positive vote patterns
        positive_patterns = [
            "sou a favor", "a favor", "apoio", "concordo", "aprovo",
            "sim", "é boa", "gosto", "muito bom", "excelente",
            "vote sim", "voto sim", "favor", "positivo"
        ]
        
        # Negative vote patterns  
        negative_patterns = [
            "sou contra", "contra", "não apoio", "discordo", "rejeito",
            "não", "é ruim", "não gosto", "péssimo", "terrível",
            "vote não", "voto não", "negativo"
        ]
        
        # Neutral vote patterns
        neutral_patterns = [
            "neutro", "indeciso", "não sei", "tanto faz", "sem opinião",
            "preciso pensar", "não tenho certeza", "meio termo"
        ]
        
        # Check patterns
        for pattern in positive_patterns:
            if pattern in message_lower:
                return {
                    "vote_choice": "favor",
                    "confidence": "high" if len(pattern) > 3 else "medium",
                    "original_text": message
                }
        
        for pattern in negative_patterns:
            if pattern in message_lower:
                return {
                    "vote_choice": "contra", 
                    "confidence": "high" if len(pattern) > 3 else "medium",
                    "original_text": message
                }
        
        for pattern in neutral_patterns:
            if pattern in message_lower:
                return {
                    "vote_choice": "neutro",
                    "confidence": "medium",
                    "original_text": message
                }
        
        return None
    
    def extract_vote_comment(self, message: str, vote_choice: str) -> Optional[str]:
        """
        Extract comment from voting message
        
        Args:
            message: User message text
            vote_choice: Detected vote choice
            
        Returns:
            Extracted comment or None
        """
        message_clean = message.strip()
        
        # If message is longer than just the vote choice, treat as comment
        vote_keywords = {
            "favor": ["favor", "apoio", "concordo", "sim", "aprovo"],
            "contra": ["contra", "não apoio", "discordo", "não", "rejeito"],
            "neutro": ["neutro", "indeciso", "não sei", "tanto faz"]
        }
        
        keywords = vote_keywords.get(vote_choice, [])
        
        # Check if message contains more than just vote keywords
        words = message_clean.lower().split()
        non_vote_words = []
        
        for word in words:
            if not any(keyword in word for keyword in keywords):
                non_vote_words.append(word)
        
        # If there are substantial non-vote words, treat as comment
        if len(non_vote_words) > 2:
            return message_clean
        
        return None
    
    def _calculate_level(self, points: int) -> str:
        """Calculate citizen level from points"""
        if points < 100:
            return "Iniciante 🌱"
        elif points < 300:
            return "Ativo ⚡"
        elif points < 700:
            return "Engajado 🔥"
        elif points < 1500:
            return "Influenciador 🎯"
        else:
            return "Lendário 👑"
