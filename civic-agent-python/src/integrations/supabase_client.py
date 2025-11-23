"""
Supabase Client for database operations
Handles citizen management, interactions, gamification and legislation data
"""
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime
import uuid
from supabase import create_client, Client

logger = logging.getLogger(__name__)

class SupabaseClient:
    """Client for Supabase database operations"""
    
    def __init__(self, url: str, key: str, service_key: Optional[str] = None):
        self.url = url
        self.key = key
        self.service_key = service_key
        self.client: Client = create_client(url, service_key or key)
    
    # CITIZEN OPERATIONS
    
    async def get_citizen_profile(self, phone_number: str) -> Dict[str, Any]:
        """
        Get citizen profile by phone number (SILENT operation)
        
        Args:
            phone_number: Citizen's phone number
            
        Returns:
            Normalized citizen profile data
        """
        try:
            response = self.client.table("Citizens").select("*").eq("Phone", phone_number).limit(1).execute()
            
            if response.data and len(response.data) > 0:
                citizen = response.data[0]
                return {
                    "exists": True,
                    "id": citizen.get("Id"),
                    "name": citizen.get("Name"),
                    "email": citizen.get("Email"),
                    "neighborhood": citizen.get("Neighborhood"),
                    "total_points": citizen.get("Points", 0),
                    "last_interaction": citizen.get("UpdatedAt"),
                    "created_at": citizen.get("CreatedAt")
                }
            else:
                return {
                    "exists": False,
                    "id": None,
                    "name": None,
                    "email": None,
                    "neighborhood": None,
                    "total_points": 0,
                    "last_interaction": None,
                    "created_at": None
                }
                
        except Exception as e:
            logger.error(f"Error getting citizen profile for {phone_number}: {e}")
            raise
    
    async def update_last_interaction(self, phone_number: str) -> Dict[str, Any]:
        """
        Update last interaction timestamp (SILENT operation)
        
        Args:
            phone_number: Citizen's phone number
            
        Returns:
            Update result
        """
        try:
            now = datetime.utcnow().isoformat()
            
            response = self.client.table("Citizens").update({
                "UpdatedAt": now
            }).eq("Phone", phone_number).execute()
            
            logger.debug(f"Updated last interaction for {phone_number}")
            return {
                "success": True,
                "updated_at": now
            }
            
        except Exception as e:
            logger.error(f"Error updating last interaction for {phone_number}: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def upsert_citizen(
        self, 
        phone_number: str, 
        name: Optional[str] = None,
        email: Optional[str] = None,
        neighborhood: Optional[str] = None,
        points_delta: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Create or update citizen record with progressive data collection
        
        Args:
            phone_number: Citizen's phone number (unique identifier)
            name: Citizen's name (optional)
            email: Citizen's email (optional)
            neighborhood: Citizen's neighborhood (optional)
            points_delta: Points to add (optional)
            
        Returns:
            Upsert result with citizen data
        """
        try:
            # First check if citizen exists
            existing = await self.get_citizen_profile(phone_number)
            now = datetime.utcnow().isoformat()
            
            if not existing["exists"]:
                # Create new citizen
                new_citizen_id = str(uuid.uuid4())
                
                citizen_data = {
                    "Id": new_citizen_id,
                    "Phone": phone_number,
                    "Name": name if name else "Não informado",
                    "Email": email if email else f"{phone_number}@placeholder.com",
                    "Neighborhood": neighborhood if neighborhood else "Não informado",
                    "Points": points_delta if points_delta and points_delta > 0 else 50,  # Welcome points
                    "CreatedAt": now,
                    "UpdatedAt": now
                }
                
                response = self.client.table("Citizens").insert(citizen_data).execute()
                
                logger.info(f"Created new citizen: {phone_number}")
                return {
                    "success": True,
                    "created": True,
                    "id": new_citizen_id,
                    "name": citizen_data["Name"],
                    "email": citizen_data["Email"],
                    "neighborhood": citizen_data["Neighborhood"],
                    "phone": phone_number,
                    "points": citizen_data["Points"]
                }
                
            else:
                # Update existing citizen
                update_data = {"UpdatedAt": now}
                
                # Update only provided fields
                if name:
                    update_data["Name"] = name
                if email:
                    update_data["Email"] = email
                if neighborhood:
                    update_data["Neighborhood"] = neighborhood
                
                # Handle points addition
                if points_delta:
                    current_points = existing["total_points"] or 0
                    update_data["Points"] = current_points + points_delta
                
                response = self.client.table("Citizens").update(update_data).eq("Phone", phone_number).execute()
                
                # Get updated data
                updated_citizen = await self.get_citizen_profile(phone_number)
                
                logger.info(f"Updated existing citizen: {phone_number}")
                return {
                    "success": True,
                    "created": False,
                    "id": updated_citizen["id"],
                    "name": updated_citizen["name"],
                    "email": updated_citizen["email"],
                    "neighborhood": updated_citizen["neighborhood"],
                    "phone": phone_number,
                    "points": updated_citizen["total_points"]
                }
                
        except Exception as e:
            logger.error(f"Error upserting citizen {phone_number}: {e}")
            raise
    
    # INTERACTION OPERATIONS
    
    async def save_citizen_interaction(
        self,
        phone_number: str,
        interaction_type: str,
        content: str,
        topic: str,
        points_awarded: int,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Save detailed citizen interaction for history tracking
        
        Args:
            phone_number: Citizen's phone number
            interaction_type: Type of interaction ('cadastro', 'consulta', 'voto', etc.)
            content: Interaction content/description
            topic: Topic/category of interaction
            points_awarded: Points awarded for this interaction
            metadata: Additional interaction metadata
            
        Returns:
            Save result
        """
        try:
            interaction_data = {
                "Phone": phone_number,
                "InteractionType": interaction_type,
                "Content": content,
                "Topic": topic,
                "PointsAwarded": points_awarded,
                "Metadata": metadata or {},
                "CreatedAt": datetime.utcnow().isoformat()
            }
            
            response = self.client.table("CitizenInteractions").insert(interaction_data).execute()
            
            logger.info(f"Saved interaction for {phone_number}: {interaction_type}")
            return {
                "success": True,
                "interaction_id": response.data[0]["Id"] if response.data else None
            }
            
        except Exception as e:
            logger.error(f"Error saving interaction for {phone_number}: {e}")
            raise
    
    # LEGISLATION OPERATIONS
    
    async def search_legislation(
        self,
        query: str,
        status: Optional[str] = None,
        category: Optional[str] = None,
        limit: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Search legislation by query with optional filters
        
        Args:
            query: Search query
            status: Optional status filter ('em_tramitacao', 'aprovado', etc.)
            category: Optional category filter ('transporte', 'saude', etc.)
            limit: Maximum results to return
            
        Returns:
            List of matching legislation
        """
        try:
            # Build query
            db_query = self.client.table("Legislation").select("*")
            
            # Apply filters
            if status:
                db_query = db_query.eq("Status", status)
            if category:
                db_query = db_query.eq("Category", category)
            
            # Text search (simple implementation - could be enhanced with full-text search)
            db_query = db_query.or_(f"Title.ilike.%{query}%,Summary.ilike.%{query}%")
            
            # Limit results
            db_query = db_query.limit(limit)
            
            response = db_query.execute()
            
            logger.info(f"Found {len(response.data)} legislation items for query: {query}")
            return response.data
            
        except Exception as e:
            logger.error(f"Error searching legislation: {e}")
            raise
    
    async def get_legislation_local_impact(self, legislation_id: int, region: str) -> Dict[str, Any]:
        """
        Get local impact data for legislation in specific region
        
        Args:
            legislation_id: ID of the legislation
            region: Region/neighborhood name
            
        Returns:
            Local impact data
        """
        try:
            response = self.client.table("LegislationImpact").select("*").eq("LegislationId", legislation_id).eq("Region", region).execute()
            
            if response.data and len(response.data) > 0:
                impact = response.data[0]
                return {
                    "families_impacted": impact.get("FamiliesImpacted", 0),
                    "cost_per_year": impact.get("CostPerYear", 0),
                    "implementation_time_months": impact.get("ImplementationTimeMonths", 0),
                    "examples": impact.get("Examples", [])
                }
            else:
                # Return default/estimated impact if no specific data
                return {
                    "families_impacted": 100,  # Default estimate
                    "cost_per_year": 500000,  # Default estimate
                    "implementation_time_months": 6,  # Default estimate
                    "examples": [f"Implementação prevista para {region}"]
                }
                
        except Exception as e:
            logger.error(f"Error getting legislation impact: {e}")
            # Return default impact on error
            return {
                "families_impacted": 100,
                "cost_per_year": 500000,
                "implementation_time_months": 6,
                "examples": ["Impacto sendo calculado"]
            }
    
    # VOTING OPERATIONS
    
    async def register_citizen_vote(
        self,
        phone_number: str,
        legislation_id: int,
        vote: str,
        comment: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Register citizen vote on legislation
        
        Args:
            phone_number: Citizen's phone number
            legislation_id: ID of the legislation
            vote: Vote choice ('favor', 'contra', 'neutro')
            comment: Optional vote comment
            
        Returns:
            Vote registration result
        """
        try:
            vote_data = {
                "Phone": phone_number,
                "LegislationId": legislation_id,
                "Vote": vote,
                "Comment": comment,
                "CreatedAt": datetime.utcnow().isoformat()
            }
            
            # Check for existing vote and update or insert
            existing_response = self.client.table("CitizenVotes").select("*").eq("Phone", phone_number).eq("LegislationId", legislation_id).execute()
            
            if existing_response.data and len(existing_response.data) > 0:
                # Update existing vote
                response = self.client.table("CitizenVotes").update({
                    "Vote": vote,
                    "Comment": comment,
                    "UpdatedAt": datetime.utcnow().isoformat()
                }).eq("Phone", phone_number).eq("LegislationId", legislation_id).execute()
                
                logger.info(f"Updated vote for {phone_number} on legislation {legislation_id}")
            else:
                # Insert new vote
                response = self.client.table("CitizenVotes").insert(vote_data).execute()
                
                logger.info(f"Registered new vote for {phone_number} on legislation {legislation_id}")
            
            return {
                "success": True,
                "vote_id": response.data[0]["Id"] if response.data else None
            }
            
        except Exception as e:
            logger.error(f"Error registering vote: {e}")
            raise
    
    # PROPOSAL OPERATIONS
    
    async def save_citizen_proposal(
        self,
        phone_number: str,
        title: str,
        description: str,
        category: str,
        priority: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Save citizen proposal/suggestion
        
        Args:
            phone_number: Citizen's phone number
            title: Proposal title
            description: Proposal description
            category: Proposal category
            priority: Proposal priority ('baixa', 'media', 'alta')
            
        Returns:
            Proposal save result
        """
        try:
            proposal_data = {
                "Phone": phone_number,
                "Title": title,
                "Description": description,
                "Category": category,
                "Priority": priority or "media",
                "Status": "submitted",
                "CreatedAt": datetime.utcnow().isoformat()
            }
            
            response = self.client.table("CitizenProposals").insert(proposal_data).execute()
            
            proposal_id = response.data[0]["Id"] if response.data else None
            logger.info(f"Saved proposal for {phone_number}: {title}")
            
            return {
                "success": True,
                "proposal_id": proposal_id
            }
            
        except Exception as e:
            logger.error(f"Error saving proposal: {e}")
            raise
    
    # FEEDBACK OPERATIONS
    
    async def register_feedback(
        self,
        phone_number: str,
        service_type: str,
        rating: int,
        comment: str,
        location: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Register citizen feedback on public service
        
        Args:
            phone_number: Citizen's phone number
            service_type: Type of service ('saude', 'educacao', etc.)
            rating: Service rating (1-5)
            comment: Feedback comment
            location: Service location
            
        Returns:
            Feedback registration result
        """
        try:
            feedback_data = {
                "Phone": phone_number,
                "ServiceType": service_type,
                "Rating": rating,
                "Comment": comment,
                "Location": location,
                "CreatedAt": datetime.utcnow().isoformat()
            }
            
            response = self.client.table("CitizenFeedback").insert(feedback_data).execute()
            
            feedback_id = response.data[0]["Id"] if response.data else None
            logger.info(f"Registered feedback for {phone_number}: {service_type} - {rating} stars")
            
            return {
                "success": True,
                "feedback_id": feedback_id
            }
            
        except Exception as e:
            logger.error(f"Error registering feedback: {e}")
            raise
    
    # RANKING OPERATIONS
    
    async def get_regional_ranking(self, region: str, limit: int = 10) -> Dict[str, Any]:
        """
        Get regional ranking of most engaged citizens
        
        Args:
            region: Region/neighborhood name
            limit: Maximum results to return
            
        Returns:
            Regional ranking data
        """
        try:
            # Get top citizens in region
            response = self.client.table("Citizens").select("Name, Points, Neighborhood").eq("Neighborhood", region).order("Points", desc=True).limit(limit).execute()
            
            top_citizens = []
            for citizen in response.data:
                level = self._calculate_citizen_level(citizen["Points"])
                top_citizens.append({
                    "name": citizen["Name"],
                    "points": citizen["Points"],
                    "level": level
                })
            
            # Find user position (would need phone_number parameter for this)
            # For now, return structure without user position
            
            logger.info(f"Retrieved regional ranking for {region}")
            return {
                "top_citizens": top_citizens,
                "user_position": None,  # Would need phone_number to calculate
                "user_points": None     # Would need phone_number to calculate
            }
            
        except Exception as e:
            logger.error(f"Error getting regional ranking: {e}")
            raise
    
    def _calculate_citizen_level(self, points: int) -> str:
        """
        Calculate citizen level based on points
        
        Args:
            points: Total citizen points
            
        Returns:
            Level name with emoji
        """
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
