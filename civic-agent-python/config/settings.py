"""
Application settings and configuration
"""
import os
from typing import Optional
from pydantic import BaseSettings, Field

class Settings(BaseSettings):
    """Application settings loaded from environment variables"""
    
    # Evolution API Configuration
    evolution_api_url: str = Field(..., env="EVOLUTION_API_URL")
    evolution_api_key: str = Field(..., env="EVOLUTION_API_KEY") 
    evolution_instance_name: str = Field(..., env="EVOLUTION_INSTANCE_NAME")
    
    # Supabase Configuration
    supabase_url: str = Field(..., env="SUPABASE_URL")
    supabase_key: str = Field(..., env="SUPABASE_KEY")
    supabase_service_key: Optional[str] = Field(None, env="SUPABASE_SERVICE_KEY")
    
    # OpenAI Configuration
    openai_api_key: str = Field(..., env="OPENAI_API_KEY")
    openai_model: str = Field(default="gpt-4o-mini", env="OPENAI_MODEL")
    
    # Google Gemini Configuration (optional)
    google_gemini_api_key: Optional[str] = Field(None, env="GOOGLE_GEMINI_API_KEY")
    
    # Server Configuration
    port: int = Field(default=8000, env="PORT")
    host: str = Field(default="0.0.0.0", env="HOST")
    debug: bool = Field(default=False, env="DEBUG")
    environment: str = Field(default="development", env="ENVIRONMENT")
    
    # Database Configuration
    postgres_url: Optional[str] = Field(None, env="POSTGRES_URL")
    postgres_host: str = Field(default="localhost", env="POSTGRES_HOST")
    postgres_port: int = Field(default=5432, env="POSTGRES_PORT")
    postgres_user: str = Field(default="postgres", env="POSTGRES_USER")
    postgres_password: str = Field(default="password", env="POSTGRES_PASSWORD")
    postgres_db: str = Field(default="civic_agent", env="POSTGRES_DB")
    
    # Logging Configuration
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    log_format: str = Field(default="json", env="LOG_FORMAT")
    
    # Agent Configuration
    max_conversation_context: int = Field(default=15, env="MAX_CONVERSATION_CONTEXT")
    default_welcome_points: int = Field(default=50, env="DEFAULT_WELCOME_POINTS")
    agent_response_timeout: int = Field(default=30, env="AGENT_RESPONSE_TIMEOUT")
    
    # Gamification Configuration
    points_consultation: int = Field(default=5, env="POINTS_CONSULTATION")
    points_vote: int = Field(default=10, env="POINTS_VOTE")
    points_proposal: int = Field(default=30, env="POINTS_PROPOSAL")
    points_feedback: int = Field(default=15, env="POINTS_FEEDBACK")
    points_sharing: int = Field(default=20, env="POINTS_SHARING")
    points_registration: int = Field(default=50, env="POINTS_REGISTRATION")
    
    # Message Configuration
    max_message_length: int = Field(default=3000, env="MAX_MESSAGE_LENGTH")
    max_paragraphs: int = Field(default=3, env="MAX_PARAGRAPHS")
    default_language: str = Field(default="pt-BR", env="DEFAULT_LANGUAGE")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False
        
    @property
    def postgres_url_complete(self) -> str:
        """Build complete PostgreSQL URL"""
        if self.postgres_url:
            return self.postgres_url
        return f"postgresql://{self.postgres_user}:{self.postgres_password}@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
    
    @property
    def is_production(self) -> bool:
        """Check if running in production environment"""
        return self.environment.lower() == "production"
    
    @property
    def is_development(self) -> bool:
        """Check if running in development environment"""
        return self.environment.lower() == "development"

# Global settings instance
settings = Settings()

# Validation on import
if not all([
    settings.evolution_api_url,
    settings.evolution_api_key,
    settings.evolution_instance_name,
    settings.supabase_url,
    settings.supabase_key,
    settings.openai_api_key
]):
    raise ValueError(
        "Missing required environment variables. Please check your .env file and ensure all required variables are set."
    )
