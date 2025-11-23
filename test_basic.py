"""
Quick test script to verify the basic functionality without requiring an API key.
"""

from src.document_agent import (
    DocumentInformationAgent,
    InformationType,
    DocumentFetcher,
)

print("=" * 80)
print("Document Information Agent - Basic Functionality Test")
print("=" * 80)

# Test 1: Create Information Types
print("\n1. Testing InformationType creation...")
info_types = [
    InformationType(
        name="main_topic",
        description="The main topic or subject of the document"
    ),
    InformationType(
        name="key_facts",
        description="Important facts, statistics, or data points"
    ),
]
print(f"✓ Created {len(info_types)} information types")
for info in info_types:
    print(f"  - {info.name}: {info.description}")

# Test 2: Create Document Fetcher
print("\n2. Testing DocumentFetcher...")
fetcher = DocumentFetcher()
print(f"✓ Created DocumentFetcher: {fetcher.name}")

# Test 3: Test fetching a simple webpage
print("\n3. Testing document fetching from a simple URL...")
test_url = "https://example.com"
print(f"Fetching content from: {test_url}")
content = fetcher.fetch_document_content(test_url)
if content and not content.startswith("Error"):
    print(f"✓ Successfully fetched content ({len(content)} characters)")
    print(f"  Preview: {content[:100]}...")
else:
    print(f"✗ Failed to fetch content: {content}")

# Test 4: Create Agent (without running it)
print("\n4. Testing DocumentInformationAgent creation...")
agent = DocumentInformationAgent(model="gpt-4o-mini")
print(f"✓ Created agent with model: {agent.model_name}")

# Test 5: Verify CLI script exists
print("\n5. Checking CLI script...")
import os
if os.path.exists("cli.py"):
    print("✓ CLI script exists")
else:
    print("✗ CLI script not found")

# Test 6: Verify example script exists
print("\n6. Checking example script...")
if os.path.exists("example.py"):
    print("✓ Example script exists")
else:
    print("✗ Example script not found")

print("\n" + "=" * 80)
print("Basic functionality tests completed!")
print("=" * 80)
print("\nNOTE: To run the full agent with AI analysis, you need to:")
print("1. Set OPENAI_API_KEY environment variable")
print("2. Run: python example.py")
print("   or: python cli.py <url> '[{\"name\":\"topic\",\"description\":\"Main topic\"}]'")
print("=" * 80)
