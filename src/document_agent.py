"""
Document Information Extraction Agent using Agno framework.

This module provides an AI agent that can fetch documents from URLs and extract
relevant information based on user-defined criteria.
"""

import json
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
import requests
from bs4 import BeautifulSoup
from agno.agent import Agent
from agno.models.openai import OpenAIChat
from agno.tools.toolkit import Toolkit


class InformationType(BaseModel):
    """Model for defining types of information to extract."""
    name: str = Field(..., description="Name of the information type")
    description: str = Field(..., description="Description of what to look for")


class ExtractionResult(BaseModel):
    """Model for structured extraction results."""
    url: str = Field(..., description="URL of the document")
    information_found: Dict[str, Any] = Field(
        ..., 
        description="Dictionary mapping information type names to extracted content"
    )
    metadata: Dict[str, str] = Field(
        default_factory=dict,
        description="Additional metadata about the extraction"
    )


class DocumentFetcher(Toolkit):
    """Toolkit for fetching and processing web documents."""
    
    def __init__(self):
        super().__init__(name="document_fetcher")
        self.register(self.fetch_document_content)
    
    def fetch_document_content(self, url: str) -> str:
        """
        Fetch the text content from a web URL.
        
        Args:
            url: The URL to fetch content from
            
        Returns:
            The extracted text content from the webpage
        """
        try:
            # Set a complete user agent to avoid blocks
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            }
            
            response = requests.get(url, headers=headers, timeout=30)
            response.raise_for_status()
            
            # Parse HTML content with fallback parser
            try:
                soup = BeautifulSoup(response.content, 'lxml')
            except Exception:
                # Fallback to html.parser if lxml is not available
                soup = BeautifulSoup(response.content, 'html.parser')
            
            # Remove script and style elements
            for script in soup(["script", "style"]):
                script.decompose()
            
            # Get text
            text = soup.get_text()
            
            # Clean up whitespace
            lines = (line.strip() for line in text.splitlines())
            chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
            text = ' '.join(chunk for chunk in chunks if chunk)
            
            return text
            
        except requests.RequestException as e:
            return f"Error fetching URL: {str(e)}"
        except Exception as e:
            return f"Error processing document: {str(e)}"


class DocumentInformationAgent:
    """
    AI Agent for extracting specific information from web documents.
    
    This agent can fetch documents from URLs and extract relevant information
    based on user-defined criteria.
    """
    
    def __init__(
        self,
        model: Optional[str] = None,
        api_key: Optional[str] = None
    ):
        """
        Initialize the Document Information Agent.
        
        Args:
            model: OpenAI model to use (default: gpt-4o-mini)
            api_key: OpenAI API key (if not set in environment)
        """
        self.model_name = model or "gpt-4o-mini"
        
        # Initialize the document fetcher toolkit
        self.document_fetcher = DocumentFetcher()
        
        # Initialize the agent (will be created per extraction request)
        self.agent = None
    
    def extract_information(
        self,
        url: str,
        information_types: List[InformationType],
        additional_instructions: Optional[str] = None
    ) -> ExtractionResult:
        """
        Extract specific types of information from a document at the given URL.
        
        Args:
            url: The URL of the document to analyze
            information_types: List of information types to extract
            additional_instructions: Optional additional instructions for the agent
            
        Returns:
            ExtractionResult containing the extracted information
        """
        # Build the prompt with information types
        info_types_desc = "\n".join([
            f"- {info.name}: {info.description}"
            for info in information_types
        ])
        
        instructions = f"""You are a document analysis expert. Your task is to:

1. Fetch the content from the provided URL
2. Analyze the content to find the following types of information:

{info_types_desc}

3. Extract and structure the relevant information for each type
4. Return a comprehensive analysis of what you found

For each information type, provide:
- The extracted information (if found)
- A brief explanation of where it was found
- A confidence level (high/medium/low)

If any information type is not found in the document, explicitly state that it was not found.
"""
        
        if additional_instructions:
            instructions += f"\n\nAdditional instructions:\n{additional_instructions}"
        
        # Create the agent with specific instructions
        self.agent = Agent(
            name="DocumentAnalyzer",
            model=OpenAIChat(id=self.model_name),
            tools=[self.document_fetcher],
            instructions=instructions,
            markdown=True,
            show_tool_calls=True,
        )
        
        # Create the query for the agent
        query = f"Please analyze the document at this URL: {url}"
        
        # Run the agent
        response = self.agent.run(query)
        
        # Parse the response and structure it
        # The agent will return analysis in text format
        analysis_text = response.content if hasattr(response, 'content') else str(response)
        
        # Create a structured result
        result = ExtractionResult(
            url=url,
            information_found={
                "raw_analysis": analysis_text,
                "information_types": [info.model_dump() for info in information_types]
            },
            metadata={
                "model": self.model_name,
                "status": "completed"
            }
        )
        
        return result
    
    def extract_information_as_json(
        self,
        url: str,
        information_types: List[InformationType],
        additional_instructions: Optional[str] = None
    ) -> str:
        """
        Extract information and return as JSON string.
        
        Args:
            url: The URL of the document to analyze
            information_types: List of information types to extract
            additional_instructions: Optional additional instructions
            
        Returns:
            JSON string with extraction results
        """
        result = self.extract_information(url, information_types, additional_instructions)
        return result.model_dump_json(indent=2)


def create_agent(
    model: Optional[str] = None,
    api_key: Optional[str] = None
) -> DocumentInformationAgent:
    """
    Factory function to create a DocumentInformationAgent.
    
    Args:
        model: OpenAI model to use
        api_key: OpenAI API key
        
    Returns:
        Configured DocumentInformationAgent instance
    """
    return DocumentInformationAgent(model=model, api_key=api_key)
