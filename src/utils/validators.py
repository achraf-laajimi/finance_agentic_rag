import re
from typing import Optional

def validate_ticker(ticker: str) -> bool:
    """Validate stock ticker format"""
    if not ticker:
        return False
    # Basic validation: 1-5 uppercase letters
    return bool(re.match(r'^[A-Z]{1,5}$', ticker.upper()))

def extract_ticker(text: str) -> Optional[str]:
    """Extract ticker from text"""
    # Look for common patterns like $AAPL, AAPL, etc.
    match = re.search(r'\\$?([A-Z]{1,5})\\b', text.upper())
    return match.group(1) if match else None

def parse_tool_input(input_str: str) -> tuple:
    """Parse tool input like 'AAPL,30' into components"""
    parts = input_str.split(',')
    ticker = parts[0].strip().upper()
    days = int(parts[1].strip()) if len(parts) > 1 else 30
    return ticker, days