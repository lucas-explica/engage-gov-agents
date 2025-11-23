"""
Consultation Handler - Manages legislation consultation and search
"""
import logging
from typing import Dict, Any, List, Optional
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from integrations import SupabaseClient

logger = logging.getLogger(__name__)

class ConsultationHandler:
    """Handles legislation consultation and search operations"""
    
    def __init__(self, supabase_client: SupabaseClient):
        self.supabase = supabase_client
    
    async def handle_legislation_search(
        self, 
        phone_number: str, 
        query: str, 
        citizen_data: Dict[str, Any],
        status: Optional[str] = None,
        category: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Handle legislation search and consultation
        
        Args:
            phone_number: Citizen's phone number
            query: Search query
            citizen_data: Current citizen data
            status: Optional status filter
            category: Optional category filter
            
        Returns:
            Search result and response data
        """
        try:
            # Search legislation
            legislation_results = await self.supabase.search_legislation(
                query=query,
                status=status,
                category=category,
                limit=3  # Limit to avoid overwhelming user
            )
            
            if not legislation_results:
                return {
                    "success": False,
                    "no_results": True,
                    "response_message": f"Não encontrei leis ou projetos sobre '{query}' no momento. 🔍\n\nQuer tentar com outros termos ou posso te ajudar com algo mais?",
                    "points_awarded": 0
                }
            
            # Award consultation points
            await self._award_consultation_points(phone_number, query, category or "geral")
            
            # Format response with local impact
            response_message = await self._format_legislation_response(
                legislation_results, 
                citizen_data.get("neighborhood", "sua região"),
                citizen_data.get("name", "")
            )
            
            logger.info(f"Legislation search completed for {phone_number}: {len(legislation_results)} results")
            
            return {
                "success": True,
                "legislation_results": legislation_results,
                "response_message": response_message,
                "points_awarded": 5,
                "call_to_action": "Quer deixar sua opinião sobre alguma dessas propostas? Sua participação conta! 🗳️"
            }
            
        except Exception as e:
            logger.error(f"Error handling legislation search: {e}")
            raise
    
    async def handle_legislation_detail(
        self, 
        phone_number: str, 
        legislation_id: int, 
        citizen_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Handle detailed legislation information request
        
        Args:
            phone_number: Citizen's phone number
            legislation_id: ID of specific legislation
            citizen_data: Current citizen data
            
        Returns:
            Detailed legislation information
        """
        try:
            # Get legislation details (would need to implement this method in supabase_client)
            # For now, using search with specific ID
            legislation_results = await self.supabase.search_legislation(
                query=str(legislation_id),
                limit=1
            )
            
            if not legislation_results:
                return {
                    "success": False,
                    "response_message": "Não encontrei informações sobre essa proposta específica. 🤔",
                    "points_awarded": 0
                }
            
            legislation = legislation_results[0]
            
            # Get local impact
            impact_data = await self.supabase.get_legislation_local_impact(
                legislation_id=legislation["Id"],
                region=citizen_data.get("neighborhood", "região")
            )
            
            # Award consultation points
            await self._award_consultation_points(
                phone_number, 
                f"Detalhes da {legislation['Title']}", 
                legislation.get("Category", "geral")
            )
            
            # Format detailed response
            response_message = await self._format_detailed_legislation_response(
                legislation, 
                impact_data, 
                citizen_data.get("neighborhood", "sua região")
            )
            
            return {
                "success": True,
                "legislation": legislation,
                "impact_data": impact_data,
                "response_message": response_message,
                "points_awarded": 5,
                "can_vote": True
            }
            
        except Exception as e:
            logger.error(f"Error handling legislation detail: {e}")
            raise
    
    async def _award_consultation_points(self, phone_number: str, query: str, topic: str) -> None:
        """Award points for consultation activity"""
        try:
            # Save interaction
            await self.supabase.save_citizen_interaction(
                phone_number=phone_number,
                interaction_type="consulta",
                content=f"Consultou sobre: {query}",
                topic=topic,
                points_awarded=5
            )
            
            # Add points to citizen
            await self.supabase.upsert_citizen(
                phone_number=phone_number,
                points_delta=5
            )
            
        except Exception as e:
            logger.error(f"Error awarding consultation points: {e}")
            # Don't raise exception to not block main flow
    
    async def _format_legislation_response(
        self, 
        legislation_list: List[Dict[str, Any]], 
        neighborhood: str,
        citizen_name: str
    ) -> str:
        """Format legislation search results into readable message"""
        
        response_parts = []
        
        # Greeting with name if available
        if citizen_name and citizen_name != "Não informado":
            response_parts.append(f"Oi {citizen_name}! 👋\n")
        
        response_parts.append(f"Encontrei {len(legislation_list)} proposta(s) relevante(s):\n")
        
        for i, legislation in enumerate(legislation_list, 1):
            title = legislation.get("Title", "Título não disponível")
            status = legislation.get("Status", "status indefinido")
            summary = legislation.get("Summary", "Resumo não disponível")
            
            # Translate status to Portuguese
            status_pt = self._translate_status(status)
            
            # Truncate summary if too long
            if len(summary) > 150:
                summary = summary[:150] + "..."
            
            response_parts.append(f"**{i}. {title}** ({status_pt})")
            response_parts.append(f"📋 {summary}")
            
            # Add local impact if neighborhood known
            if neighborhood and neighborhood != "Não informado":
                response_parts.append(f"🏘️ **Impacto no {neighborhood}:** Esta proposta pode afetar diretamente sua região.")
            
            response_parts.append("")  # Empty line between items
        
        # Add points notification and call to action
        response_parts.append("+5 pontos pela consulta! 🎯")
        
        return "\n".join(response_parts)
    
    async def _format_detailed_legislation_response(
        self, 
        legislation: Dict[str, Any], 
        impact_data: Dict[str, Any], 
        neighborhood: str
    ) -> str:
        """Format detailed legislation information"""
        
        title = legislation.get("Title", "Título não disponível")
        status = legislation.get("Status", "status indefinido")
        summary = legislation.get("Summary", "Resumo não disponível")
        category = legislation.get("Category", "categoria")
        
        status_pt = self._translate_status(status)
        category_pt = self._translate_category(category)
        
        response = f"""**{title}** ({status_pt})

**O que é:** {summary}

**Categoria:** {category_pt}

**No {neighborhood}:**
👥 Cerca de {impact_data.get('families_impacted', 100)} famílias seriam impactadas
💰 Custo estimado: R$ {impact_data.get('cost_per_year', 500000):,.2f} por ano
⏱️ Implementação prevista: {impact_data.get('implementation_time_months', 6)} meses

**Exemplo prático:** {impact_data.get('examples', ['Implementação prevista para sua região'])[0]}

+5 pontos pela consulta! 🎯"""
        
        return response
    
    def _translate_status(self, status: str) -> str:
        """Translate legislation status to Portuguese"""
        translations = {
            "em_tramitacao": "em tramitação",
            "aprovado": "aprovado",
            "rejeitado": "rejeitado", 
            "em_consulta": "em consulta pública",
            "sancionado": "sancionado",
            "vetado": "vetado"
        }
        return translations.get(status.lower(), status)
    
    def _translate_category(self, category: str) -> str:
        """Translate legislation category to Portuguese"""
        translations = {
            "transporte": "Transporte",
            "saude": "Saúde",
            "educacao": "Educação", 
            "seguranca": "Segurança",
            "infraestrutura": "Infraestrutura",
            "meio_ambiente": "Meio Ambiente",
            "cultura": "Cultura",
            "esporte": "Esporte",
            "assistencia_social": "Assistência Social"
        }
        return translations.get(category.lower(), category.title())
    
    def detect_legislation_query(self, message: str) -> Optional[Dict[str, Any]]:
        """
        Detect if message contains legislation query
        
        Args:
            message: User message text
            
        Returns:
            Query details or None if not a legislation query
        """
        message_lower = message.lower()
        
        # Keywords that indicate legislation queries
        legislation_keywords = [
            "lei", "leis", "projeto", "projetos", "proposta", "propostas",
            "tramitação", "aprovado", "rejeitado", "consulta", "votação",
            "câmara", "vereador", "vereadores", "prefeitura"
        ]
        
        category_keywords = {
            "transporte": ["transporte", "ônibus", "metro", "trem", "mobilidade", "trânsito", "vias"],
            "saude": ["saúde", "hospital", "posto", "upa", "médico", "enfermagem", "medicamento"],
            "educacao": ["educação", "escola", "ensino", "professor", "aluno", "universidade"],
            "seguranca": ["segurança", "policial", "guarda", "criminalidade", "violência"],
            "infraestrutura": ["infraestrutura", "obras", "asfalto", "iluminação", "saneamento"],
            "meio_ambiente": ["meio ambiente", "ambiental", "árvores", "parques", "poluição", "lixo"]
        }
        
        # Check if message contains legislation keywords
        has_legislation_keyword = any(keyword in message_lower for keyword in legislation_keywords)
        
        # Or if it's asking about specific topics
        has_topic_question = any(word in message_lower for word in ["sobre", "quero saber", "informação", "como funciona"])
        
        if has_legislation_keyword or has_topic_question:
            # Try to detect category
            detected_category = None
            for category, keywords in category_keywords.items():
                if any(keyword in message_lower for keyword in keywords):
                    detected_category = category
                    break
            
            # Extract main query terms (simple approach)
            import re
            words = re.findall(r'\b\w+\b', message_lower)
            # Filter out common stop words
            stop_words = {"o", "a", "e", "de", "da", "do", "em", "para", "com", "sobre", "como", "que", "é", "são"}
            query_words = [word for word in words if word not in stop_words and len(word) > 2]
            
            return {
                "query": " ".join(query_words[:5]),  # Limit to first 5 meaningful words
                "category": detected_category,
                "raw_message": message
            }
        
        return None
