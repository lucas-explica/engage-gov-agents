#!/usr/bin/env python3
"""
Command-line interface for the Document Information Agent.
"""

import sys
import json
import argparse
from typing import List
from dotenv import load_dotenv
from src.document_agent import (
    DocumentInformationAgent,
    InformationType,
    create_agent
)

# Load environment variables
load_dotenv()


def parse_information_types(info_types_str: str) -> List[InformationType]:
    """
    Parse information types from a JSON string.
    
    Expected format:
    [
        {"name": "topic", "description": "The main topic"},
        {"name": "facts", "description": "Key facts"}
    ]
    """
    try:
        info_list = json.loads(info_types_str)
        return [InformationType(**info) for info in info_list]
    except json.JSONDecodeError as e:
        print(f"Error parsing information types JSON: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error creating information types: {e}", file=sys.stderr)
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(
        description="Extract information from web documents using AI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Basic usage with predefined information types
  python cli.py https://example.com \\
    '[{"name":"topic","description":"Main topic"},{"name":"facts","description":"Key facts"}]'
  
  # With additional instructions
  python cli.py https://example.com \\
    '[{"name":"pricing","description":"Pricing information"}]' \\
    --instructions "Focus on subscription plans"
  
  # Output to file
  python cli.py https://example.com \\
    '[{"name":"summary","description":"Brief summary"}]' \\
    --output result.json
        """
    )
    
    parser.add_argument(
        "url",
        help="URL of the document to analyze"
    )
    
    parser.add_argument(
        "information_types",
        help='JSON array of information types to extract, e.g., \'[{"name":"topic","description":"Main topic"}]\''
    )
    
    parser.add_argument(
        "--instructions",
        "-i",
        help="Additional instructions for the agent",
        default=None
    )
    
    parser.add_argument(
        "--model",
        "-m",
        help="OpenAI model to use (default: gpt-4o-mini)",
        default="gpt-4o-mini"
    )
    
    parser.add_argument(
        "--output",
        "-o",
        help="Output file path (default: print to stdout)",
        default=None
    )
    
    parser.add_argument(
        "--pretty",
        "-p",
        action="store_true",
        help="Pretty print JSON output"
    )
    
    args = parser.parse_args()
    
    # Parse information types
    information_types = parse_information_types(args.information_types)
    
    print(f"Analyzing: {args.url}", file=sys.stderr)
    print(f"Information types: {[t.name for t in information_types]}", file=sys.stderr)
    print(f"Model: {args.model}", file=sys.stderr)
    print("Processing...\n", file=sys.stderr)
    
    # Create agent and extract information
    agent = create_agent(model=args.model)
    
    json_result = agent.extract_information_as_json(
        url=args.url,
        information_types=information_types,
        additional_instructions=args.instructions
    )
    
    # Output results
    if args.output:
        with open(args.output, 'w') as f:
            if args.pretty:
                result_dict = json.loads(json_result)
                json.dump(result_dict, f, indent=2)
            else:
                f.write(json_result)
        print(f"Results saved to: {args.output}", file=sys.stderr)
    else:
        if args.pretty:
            result_dict = json.loads(json_result)
            print(json.dumps(result_dict, indent=2))
        else:
            print(json_result)


if __name__ == "__main__":
    main()
