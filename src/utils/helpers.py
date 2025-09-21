"""
Utility helper functions for the forum scraper agent.

This module contains various helper functions used throughout the application.
"""

import re
import html
from datetime import datetime
from typing import Optional, List, Dict, Any
from urllib.parse import urlparse, urljoin, parse_qs
import unicodedata


def clean_text(text: str) -> str:
    """
    Clean and normalize text content.
    
    Args:
        text: Raw text content
        
    Returns:
        str: Cleaned text
    """
    if not text:
        return ""
    
    # Convert to string if not already
    text = str(text)
    
    # Remove HTML entities
    text = html.unescape(text)
    
    # Normalize unicode characters
    text = unicodedata.normalize('NFKD', text)
    
    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text)
    
    # Remove leading/trailing whitespace
    text = text.strip()
    
    return text


def parse_datetime(datetime_str: str) -> Optional[datetime]:
    """
    Parse datetime string into datetime object.
    
    Args:
        datetime_str: Datetime string to parse
        
    Returns:
        Optional[datetime]: Parsed datetime object, or None if parsing fails
    """
    if not datetime_str:
        return None
    
    # Clean the datetime string
    datetime_str = clean_text(datetime_str)
    
    # Common datetime patterns
    patterns = [
        # ISO format
        r'%Y-%m-%d %H:%M:%S',
        r'%Y-%m-%d %H:%M',
        r'%Y-%m-%d',
        
        # US format
        r'%m/%d/%Y %H:%M:%S',
        r'%m/%d/%Y %H:%M',
        r'%m/%d/%Y',
        
        # European format
        r'%d/%m/%Y %H:%M:%S',
        r'%d/%m/%Y %H:%M',
        r'%d/%m/%Y',
        
        # Text formats
        r'%B %d, %Y %H:%M',
        r'%B %d, %Y',
        r'%d %B %Y %H:%M',
        r'%d %B %Y',
        
        # Relative time patterns
        r'(\d+) (seconds?|minutes?|hours?|days?|weeks?|months?|years?) ago',
        r'(Yesterday|Today)',
        r'Last (week|month|year)',
        
        # Forum-specific patterns
        r'(\d{1,2})-(\d{1,2})-(\d{4})',
        r'(\d{4})-(\d{1,2})-(\d{1,2})',
    ]
    
    # Try each pattern
    for pattern in patterns:
        try:
            if 'ago' in pattern:
                # Handle relative time
                return _parse_relative_time(datetime_str)
            elif 'Yesterday' in pattern or 'Today' in pattern:
                # Handle special cases
                return _parse_special_time(datetime_str)
            else:
                # Try standard datetime parsing
                dt = datetime.strptime(datetime_str, pattern)
                return dt
        except ValueError:
            continue
    
    # Try to extract date using regex as a last resort
    return _extract_date_with_regex(datetime_str)


def _parse_relative_time(time_str: str) -> Optional[datetime]:
    """
    Parse relative time strings like "2 hours ago".
    
    Args:
        time_str: Relative time string
        
    Returns:
        Optional[datetime]: Parsed datetime object
    """
    try:
        import re
        from datetime import timedelta
        
        match = re.match(r'(\d+) (seconds?|minutes?|hours?|days?|weeks?|months?|years?) ago', time_str.lower())
        if not match:
            return None
        
        value = int(match.group(1))
        unit = match.group(2).lower()
        
        now = datetime.now()
        
        if unit.startswith('second'):
            return now - timedelta(seconds=value)
        elif unit.startswith('minute'):
            return now - timedelta(minutes=value)
        elif unit.startswith('hour'):
            return now - timedelta(hours=value)
        elif unit.startswith('day'):
            return now - timedelta(days=value)
        elif unit.startswith('week'):
            return now - timedelta(weeks=value)
        elif unit.startswith('month'):
            return now - timedelta(days=value * 30)  # Approximate
        elif unit.startswith('year'):
            return now - timedelta(days=value * 365)  # Approximate
        
        return None
    except Exception:
        return None


def _parse_special_time(time_str: str) -> Optional[datetime]:
    """
    Parse special time strings like "Yesterday" or "Today".
    
    Args:
        time_str: Special time string
        
    Returns:
        Optional[datetime]: Parsed datetime object
    """
    try:
        from datetime import timedelta
        
        time_str = time_str.lower()
        now = datetime.now()
        
        if 'yesterday' in time_str:
            return now - timedelta(days=1)
        elif 'today' in time_str:
            return now
        
        return None
    except Exception:
        return None


def _extract_date_with_regex(text: str) -> Optional[datetime]:
    """
    Extract date from text using regex patterns.
    
    Args:
        text: Text containing date information
        
    Returns:
        Optional[datetime]: Parsed datetime object
    """
    try:
        # Common date patterns
        patterns = [
            r'(\d{1,2})/(\d{1,2})/(\d{4})',
            r'(\d{4})/(\d{1,2})/(\d{1,2})',
            r'(\d{1,2})-(\d{1,2})-(\d{4})',
            r'(\d{4})-(\d{1,2})-(\d{1,2})',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                groups = match.groups()
                if len(groups) == 3:
                    # Try different date formats
                    formats = [
                        f'{groups[0]}-{groups[1]}-{groups[2]}',
                        f'{groups[2]}-{groups[1]}-{groups[0]}',
                        f'{groups[1]}-{groups[0]}-{groups[2]}',
                    ]
                    
                    for fmt in formats:
                        try:
                            return datetime.strptime(fmt, '%Y-%m-%d')
                        except ValueError:
                            continue
        
        return None
    except Exception:
        return None


def extract_domain(url: str) -> Optional[str]:
    """
    Extract domain from URL.
    
    Args:
        url: URL to extract domain from
        
    Returns:
        Optional[str]: Extracted domain, or None if invalid URL
    """
    try:
        parsed = urlparse(url)
        return parsed.netloc
    except Exception:
        return None


def is_valid_url(url: str) -> bool:
    """
    Check if a URL is valid.
    
    Args:
        url: URL to validate
        
    Returns:
        bool: True if URL is valid, False otherwise
    """
    try:
        result = urlparse(url)
        return all([result.scheme, result.netloc])
    except Exception:
        return False


def make_absolute_url(base_url: str, url: str) -> str:
    """
    Convert a relative URL to an absolute URL.
    
    Args:
        base_url: Base URL
        url: URL to convert
        
    Returns:
        str: Absolute URL
    """
    return urljoin(base_url, url)


def sanitize_filename(filename: str) -> str:
    """
    Sanitize a filename by removing invalid characters.
    
    Args:
        filename: Filename to sanitize
        
    Returns:
        str: Sanitized filename
    """
    # Remove or replace invalid characters
    invalid_chars = '<>:"/\\|?*'
    for char in invalid_chars:
        filename = filename.replace(char, '_')
    
    # Remove leading/trailing whitespace and dots
    filename = filename.strip('. ')
    
    # Limit length
    if len(filename) > 200:
        filename = filename[:200]
    
    return filename


def extract_query_param(url: str, param: str) -> Optional[str]:
    """
    Extract a query parameter from a URL.
    
    Args:
        url: URL to extract parameter from
        param: Parameter name to extract
        
    Returns:
        Optional[str]: Parameter value, or None if not found
    """
    try:
        parsed = urlparse(url)
        query_params = parse_qs(parsed.query)
        return query_params.get(param, [None])[0]
    except Exception:
        return None


def truncate_text(text: str, max_length: int = 100, suffix: str = '...') -> str:
    """
    Truncate text to a maximum length.
    
    Args:
        text: Text to truncate
        max_length: Maximum length
        suffix: Suffix to add when truncated
        
    Returns:
        str: Truncated text
    """
    if not text:
        return ""
    
    if len(text) <= max_length:
        return text
    
    return text[:max_length - len(suffix)] + suffix


def remove_html_tags(html_text: str) -> str:
    """
    Remove HTML tags from text.
    
    Args:
        html_text: HTML text to clean
        
    Returns:
        str: Text without HTML tags
    """
    if not html_text:
        return ""
    
    # Remove HTML tags
    clean = re.sub(r'<[^>]+>', '', html_text)
    
    # Clean up HTML entities
    clean = html.unescape(clean)
    
    return clean


def extract_numbers(text: str) -> List[int]:
    """
    Extract all numbers from text.
    
    Args:
        text: Text to extract numbers from
        
    Returns:
        List[int]: List of extracted numbers
    """
    if not text:
        return []
    
    numbers = re.findall(r'\d+', text)
    return [int(num) for num in numbers]


def format_file_size(size_bytes: int) -> str:
    """
    Format file size in human-readable format.
    
    Args:
        size_bytes: Size in bytes
        
    Returns:
        str: Formatted file size
    """
    if size_bytes == 0:
        return "0 B"
    
    size_names = ["B", "KB", "MB", "GB", "TB"]
    i = 0
    while size_bytes >= 1024 and i < len(size_names) - 1:
        size_bytes /= 1024.0
        i += 1
    
    return f"{size_bytes:.1f} {size_names[i]}"


def create_safe_dict(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Create a safe dictionary for JSON serialization.
    
    Args:
        data: Dictionary to make safe
        
    Returns:
        Dict[str, Any]: Safe dictionary
    """
    safe_dict = {}
    
    for key, value in data.items():
        if value is None:
            safe_dict[key] = None
        elif isinstance(value, (str, int, float, bool)):
            safe_dict[key] = value
        elif isinstance(value, datetime):
            safe_dict[key] = value.isoformat()
        elif isinstance(value, (list, tuple)):
            safe_dict[key] = [create_safe_dict(item) if isinstance(item, dict) else item for item in value]
        elif isinstance(value, dict):
            safe_dict[key] = create_safe_dict(value)
        else:
            safe_dict[key] = str(value)
    
    return safe_dict