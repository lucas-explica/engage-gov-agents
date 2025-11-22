"""
Example usage of the Document Information Agent.

This script demonstrates how to use the agent to extract specific information
from web documents.
"""

import os
from dotenv import load_dotenv
from src.document_agent import (
    DocumentInformationAgent,
    InformationType,
    create_agent
)

# Load environment variables (for OPENAI_API_KEY)
load_dotenv()


def example_basic_usage():
    """Basic example of extracting information from a URL."""
    
    # Create the agent
    agent = create_agent()
    
    # Define what types of information we want to extract
    information_types = [
        InformationType(
            name="main_topic",
            description="The main topic or subject of the document"
        ),
        InformationType(
            name="key_facts",
            description="Important facts, statistics, or data points mentioned"
        ),
        InformationType(
            name="author_info",
            description="Information about the author or source"
        ),
    ]
    
    # Example URL (you can change this to any URL you want to analyze)
    url = "https://en.wikipedia.org/wiki/Artificial_intelligence"
    
    print(f"Analyzing document at: {url}")
    print(f"Looking for: {[info.name for info in information_types]}\n")
    
    # Extract information
    result = agent.extract_information(
        url=url,
        information_types=information_types,
        additional_instructions="Focus on recent developments and practical applications."
    )
    
    print("Results:")
    print("=" * 80)
    print(f"URL: {result.url}")
    print(f"Status: {result.metadata.get('status')}")
    print("\nExtracted Information:")
    print(result.information_found.get('raw_analysis', 'No analysis available'))
    

def example_json_output():
    """Example of getting results as JSON."""
    
    agent = create_agent()
    
    information_types = [
        InformationType(
            name="technologies",
            description="Technologies, frameworks, or tools mentioned"
        ),
        InformationType(
            name="benefits",
            description="Benefits or advantages discussed"
        ),
    ]
    
    url = "https://en.wikipedia.org/wiki/Python_(programming_language)"
    
    print(f"\nAnalyzing document at: {url}")
    print("Getting results as JSON...\n")
    
    # Get results as JSON
    json_result = agent.extract_information_as_json(
        url=url,
        information_types=information_types
    )
    
    print("JSON Result:")
    print("=" * 80)
    print(json_result)


def example_custom_information():
    """Example with custom information types."""
    
    agent = create_agent()
    
    # Define custom information types based on your needs
    information_types = [
        InformationType(
            name="pricing",
            description="Any pricing information, costs, or subscription details"
        ),
        InformationType(
            name="contact_info",
            description="Contact information, emails, or support channels"
        ),
        InformationType(
            name="features",
            description="Product features or capabilities"
        ),
    ]
    
    # Use your target URL
    url = "https://www.python.org/"
    
    print(f"\nAnalyzing for custom information types at: {url}\n")
    
    result = agent.extract_information(
        url=url,
        information_types=information_types
    )
    
    print("Custom Information Extraction:")
    print("=" * 80)
    print(result.information_found.get('raw_analysis', 'No analysis available'))


if __name__ == "__main__":
    print("Document Information Agent - Examples")
    print("=" * 80)
    print()
    
    # Check if API key is set
    if not os.getenv("OPENAI_API_KEY"):
        print("WARNING: OPENAI_API_KEY not found in environment variables.")
        print("Please set it in a .env file or as an environment variable.")
        print("\nExample .env file:")
        print("OPENAI_API_KEY=sk-...")
        exit(1)
    
    # Run examples
    print("\n### Example 1: Basic Usage ###")
    example_basic_usage()
    
    print("\n\n### Example 2: JSON Output ###")
    example_json_output()
    
    print("\n\n### Example 3: Custom Information Types ###")
    example_custom_information()
    
    print("\n" + "=" * 80)
    print("Examples completed!")
