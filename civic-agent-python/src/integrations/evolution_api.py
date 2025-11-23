"""
Evolution API Client for WhatsApp Integration
Handles webhook reception and message sending through Evolution API
"""
import json
from typing import Dict, Any, Optional
import httpx
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

class EvolutionAPIClient:
    """Client for Evolution API WhatsApp integration"""
    
    def __init__(self, base_url: str, api_key: str, instance_name: str):
        self.base_url = base_url.rstrip('/')
        self.api_key = api_key
        self.instance_name = instance_name
        self.headers = {
            "apikey": api_key,
            "Content-Type": "application/json"
        }
    
    async def send_message(self, phone_number: str, message: str) -> Dict[str, Any]:
        """
        Send text message to WhatsApp number
        
        Args:
            phone_number: Target phone number (format: 5511999999999)
            message: Text message to send
            
        Returns:
            API response dictionary
        """
        url = f"{self.base_url}/message/sendText/{self.instance_name}"
        
        payload = {
            "number": phone_number,
            "text": message
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    url, 
                    headers=self.headers, 
                    json=payload,
                    timeout=30
                )
                response.raise_for_status()
                
                result = response.json()
                logger.info(f"Message sent successfully to {phone_number}")
                return result
                
        except httpx.HTTPError as e:
            logger.error(f"Failed to send message to {phone_number}: {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error sending message: {e}")
            raise
    
    async def send_multiple_messages(self, phone_number: str, messages: list[str]) -> list[Dict[str, Any]]:
        """
        Send multiple text messages sequentially with small delay
        
        Args:
            phone_number: Target phone number
            messages: List of text messages to send
            
        Returns:
            List of API responses
        """
        results = []
        
        for i, message in enumerate(messages):
            try:
                result = await self.send_message(phone_number, message)
                results.append(result)
                
                # Small delay between messages to avoid rate limiting
                if i < len(messages) - 1:
                    import asyncio
                    await asyncio.sleep(0.5)
                    
            except Exception as e:
                logger.error(f"Failed to send message {i+1}/{len(messages)}: {e}")
                results.append({"error": str(e)})
        
        return results
    
    async def get_base64_from_media(self, message_id: str, convert_to_mp4: bool = False) -> Dict[str, Any]:
        """
        Get base64 content from media message (audio, image, video)
        
        Args:
            message_id: WhatsApp message ID containing media
            convert_to_mp4: Whether to convert video to MP4
            
        Returns:
            API response with base64 content
        """
        url = f"{self.base_url}/getBase64FromMediaMessage/{self.instance_name}"
        
        payload = {
            "message": {
                "key": {
                    "id": message_id
                }
            },
            "convertToMp4": convert_to_mp4
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    url,
                    headers=self.headers,
                    json=payload,
                    timeout=60  # Media processing can take longer
                )
                response.raise_for_status()
                
                result = response.json()
                logger.info(f"Retrieved base64 from media message {message_id}")
                return result
                
        except httpx.HTTPError as e:
            logger.error(f"Failed to get base64 from media {message_id}: {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error getting media base64: {e}")
            raise
    
    def extract_phone_number(self, webhook_data: Dict[str, Any]) -> Optional[str]:
        """
        Extract phone number from webhook data
        
        Args:
            webhook_data: Webhook payload from Evolution API
            
        Returns:
            Clean phone number (digits only) or None if not found
        """
        try:
            # Get remoteJid from webhook data
            remote_jid = webhook_data.get("body", {}).get("data", {}).get("key", {}).get("remoteJid", "")
            
            if not remote_jid:
                logger.warning("No remoteJid found in webhook data")
                return None
            
            # Remove all non-numeric characters
            phone_number = ''.join(filter(str.isdigit, remote_jid))
            
            if not phone_number:
                logger.warning(f"No digits found in remoteJid: {remote_jid}")
                return None
                
            logger.debug(f"Extracted phone number: {phone_number}")
            return phone_number
            
        except Exception as e:
            logger.error(f"Error extracting phone number: {e}")
            return None
    
    def extract_message_content(self, webhook_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Extract message content and metadata from webhook
        
        Args:
            webhook_data: Webhook payload from Evolution API
            
        Returns:
            Dictionary with extracted message data
        """
        try:
            data = webhook_data.get("body", {}).get("data", {})
            message = data.get("message", {})
            
            result = {
                "message_id": data.get("key", {}).get("id"),
                "message_type": data.get("messageType"),
                "push_name": data.get("pushName"),
                "timestamp": data.get("messageTimestamp"),
                "status": data.get("status"),
                "text": None,
                "audio_id": None,
                "has_media": False
            }
            
            # Extract text content
            if result["message_type"] == "conversation":
                result["text"] = message.get("conversation", "")
            elif result["message_type"] == "extendedTextMessage":
                result["text"] = message.get("extendedTextMessage", {}).get("text", "")
            elif result["message_type"] == "audioMessage":
                result["has_media"] = True
                result["audio_id"] = result["message_id"]
            
            # Clean and validate text
            if result["text"]:
                result["text"] = result["text"].strip()
            
            logger.debug(f"Extracted message content: type={result['message_type']}, has_text={bool(result['text'])}, has_media={result['has_media']}")
            return result
            
        except Exception as e:
            logger.error(f"Error extracting message content: {e}")
            return {
                "message_id": None,
                "message_type": "unknown",
                "push_name": None,
                "timestamp": None,
                "status": None,
                "text": None,
                "audio_id": None,
                "has_media": False,
                "error": str(e)
            }
    
    def is_delivery_acknowledgment(self, webhook_data: Dict[str, Any]) -> bool:
        """
        Check if webhook is a delivery acknowledgment (should be ignored)
        
        Args:
            webhook_data: Webhook payload from Evolution API
            
        Returns:
            True if this is a delivery ack, False otherwise
        """
        try:
            status = webhook_data.get("body", {}).get("data", {}).get("status")
            return status == "DELIVERY_ACK"
        except Exception:
            return False
    
    def validate_webhook_data(self, webhook_data: Dict[str, Any]) -> tuple[bool, str]:
        """
        Validate incoming webhook data
        
        Args:
            webhook_data: Webhook payload to validate
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        try:
            # Check if it's a delivery acknowledgment
            if self.is_delivery_acknowledgment(webhook_data):
                return False, "Delivery acknowledgment - ignoring"
            
            # Check required fields
            data = webhook_data.get("body", {}).get("data", {})
            if not data:
                return False, "Missing data in webhook payload"
            
            # Check if we have a valid remote JID
            remote_jid = data.get("key", {}).get("remoteJid")
            if not remote_jid:
                return False, "Missing remoteJid in webhook data"
            
            # Check message type
            message_type = data.get("messageType")
            valid_types = ["conversation", "extendedTextMessage", "audioMessage"]
            if message_type not in valid_types:
                return False, f"Unsupported message type: {message_type}"
            
            return True, "Valid webhook data"
            
        except Exception as e:
            return False, f"Validation error: {e}"
