"""
Tests for the Document Information Agent.
"""

import pytest
from src.document_agent import (
    InformationType,
    ExtractionResult,
    DocumentFetcher,
    DocumentInformationAgent,
    create_agent
)


class TestInformationType:
    """Tests for InformationType model."""
    
    def test_create_information_type(self):
        """Test creating an InformationType."""
        info_type = InformationType(
            name="test_type",
            description="This is a test type"
        )
        assert info_type.name == "test_type"
        assert info_type.description == "This is a test type"
    
    def test_information_type_dict(self):
        """Test converting InformationType to dict."""
        info_type = InformationType(
            name="topic",
            description="Main topic"
        )
        info_dict = info_type.model_dump()
        assert info_dict["name"] == "topic"
        assert info_dict["description"] == "Main topic"


class TestExtractionResult:
    """Tests for ExtractionResult model."""
    
    def test_create_extraction_result(self):
        """Test creating an ExtractionResult."""
        result = ExtractionResult(
            url="https://example.com",
            information_found={"test": "data"},
            metadata={"status": "ok"}
        )
        assert result.url == "https://example.com"
        assert result.information_found == {"test": "data"}
        assert result.metadata["status"] == "ok"
    
    def test_extraction_result_json(self):
        """Test converting ExtractionResult to JSON."""
        result = ExtractionResult(
            url="https://example.com",
            information_found={"test": "data"},
            metadata={"status": "ok"}
        )
        json_str = result.model_dump_json()
        assert "https://example.com" in json_str
        assert "test" in json_str


class TestDocumentFetcher:
    """Tests for DocumentFetcher toolkit."""
    
    def test_create_document_fetcher(self):
        """Test creating a DocumentFetcher."""
        fetcher = DocumentFetcher()
        assert fetcher is not None
        assert fetcher.name == "document_fetcher"
    
    def test_fetch_invalid_url(self):
        """Test fetching from an invalid URL."""
        fetcher = DocumentFetcher()
        result = fetcher.fetch_document_content("https://invalid-url-that-does-not-exist-12345.com")
        assert "Error" in result


class TestDocumentInformationAgent:
    """Tests for DocumentInformationAgent."""
    
    def test_create_agent(self):
        """Test creating an agent."""
        agent = DocumentInformationAgent()
        assert agent is not None
        assert agent.model_name == "gpt-4o-mini"
    
    def test_create_agent_with_model(self):
        """Test creating an agent with specific model."""
        agent = DocumentInformationAgent(model="gpt-4")
        assert agent.model_name == "gpt-4"
    
    def test_create_agent_factory(self):
        """Test the create_agent factory function."""
        agent = create_agent()
        assert isinstance(agent, DocumentInformationAgent)
        assert agent.model_name == "gpt-4o-mini"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
