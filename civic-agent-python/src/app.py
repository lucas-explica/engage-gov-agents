"""
FastAPI application for Civic Agent
Provides webhook endpoint for Evolution API integration
"""
import logging
import sys
import os
from contextlib import asynccontextmanager
from typing import Dict, Any

# Add src to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__)))

from fastapi import FastAPI, HTTPException, Request, BackgroundTasks
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

# Import project modules
from config import settings
from integrations import EvolutionAPIClient, SupabaseClient, OpenAIClient
from agents import CivicAgent

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper()),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Global variables for clients
civic_agent: CivicAgent = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    # Startup
    logger.info("Starting Civic Agent application...")
    
    # Initialize clients
    global civic_agent
    
    try:
        evolution_client = EvolutionAPIClient(
            base_url=settings.evolution_api_url,
            api_key=settings.evolution_api_key,
            instance_name=settings.evolution_instance_name
        )
        
        supabase_client = SupabaseClient(
            url=settings.supabase_url,
            key=settings.supabase_key,
            service_key=settings.supabase_service_key
        )
        
        openai_client = OpenAIClient(
            api_key=settings.openai_api_key,
            model=settings.openai_model
        )
        
        # Initialize main agent
        civic_agent = CivicAgent(
            evolution_client=evolution_client,
            supabase_client=supabase_client,
            openai_client=openai_client
        )
        
        logger.info("Civic Agent initialized successfully")
        
    except Exception as e:
        logger.error(f"Failed to initialize Civic Agent: {e}")
        raise
    
    yield
    
    # Shutdown
    logger.info("Shutting down Civic Agent application...")

# Create FastAPI application
app = FastAPI(
    title="Civic Agent API",
    description="Conversational agent for civic engagement via WhatsApp",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "civic-agent",
        "version": "1.0.0",
        "environment": settings.environment
    }

@app.get("/health")
async def health_check():
    """Detailed health check"""
    return {
        "status": "healthy",
        "timestamp": "2024-01-01T00:00:00Z",
        "checks": {
            "agent_initialized": civic_agent is not None,
            "environment": settings.environment,
            "debug_mode": settings.debug
        }
    }

@app.post("/webhook/evolution")
async def evolution_webhook(request: Request, background_tasks: BackgroundTasks):
    """
    Webhook endpoint for Evolution API
    Receives WhatsApp messages and processes them through the Civic Agent
    """
    try:
        # Get webhook data
        webhook_data = await request.json()
        
        logger.info(f"Received webhook from Evolution API")
        logger.debug(f"Webhook data: {webhook_data}")
        
        if not civic_agent:
            logger.error("Civic Agent not initialized")
            raise HTTPException(status_code=500, detail="Agent not initialized")
        
        # Process webhook in background to return quickly
        background_tasks.add_task(process_webhook_background, webhook_data)
        
        # Return immediate response to Evolution API
        return JSONResponse(
            status_code=200,
            content={"status": "received", "message": "Webhook processed"}
        )
        
    except Exception as e:
        logger.error(f"Error processing webhook: {e}")
        return JSONResponse(
            status_code=500,
            content={"status": "error", "message": str(e)}
        )

async def process_webhook_background(webhook_data: Dict[str, Any]):
    """Process webhook in background task"""
    try:
        result = await civic_agent.process_webhook(webhook_data)
        logger.info(f"Webhook processing completed: {result.get('success', False)}")
        
    except Exception as e:
        logger.error(f"Error in background webhook processing: {e}")

@app.post("/webhook/test")
async def test_webhook(request: Request):
    """Test endpoint for webhook functionality"""
    try:
        data = await request.json()
        logger.info(f"Test webhook received: {data}")
        
        # Simulate processing
        return {
            "status": "success",
            "received_data": data,
            "agent_available": civic_agent is not None
        }
        
    except Exception as e:
        logger.error(f"Error in test webhook: {e}")
        return JSONResponse(
            status_code=500,
            content={"status": "error", "message": str(e)}
        )

@app.get("/status/agent")
async def agent_status():
    """Get agent status and statistics"""
    if not civic_agent:
        return JSONResponse(
            status_code=503,
            content={"status": "unavailable", "message": "Agent not initialized"}
        )
    
    return {
        "status": "available",
        "conversation_contexts": len(civic_agent.conversation_contexts),
        "settings": {
            "evolution_instance": settings.evolution_instance_name,
            "openai_model": settings.openai_model,
            "environment": settings.environment
        }
    }

if __name__ == "__main__":
    # Run with uvicorn
    uvicorn.run(
        "app:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level=settings.log_level.lower()
    )
