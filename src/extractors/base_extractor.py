"""
Base extractor class for forum data extraction.

This module provides the base functionality for extracting data from forum pages.
Platform-specific extractors should inherit from this class.
"""

import re
from abc import ABC, abstractmethod
from datetime import datetime
from typing import List, Optional, Dict, Any, Tuple
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup, Tag

from ..models.forum_post import ForumPost
from ..models.forum_topic import ForumTopic
from ..utils.helpers import clean_text, parse_datetime


class BaseExtractor(ABC):
    """
    Base class for forum data extractors.
    
    This class provides common functionality for extracting data from forum pages.
    Platform-specific extractors should inherit from this class and implement
    the abstract methods.
    """
    
    def __init__(self, base_url: str, platform: str):
        """
        Initialize the base extractor.
        
        Args:
            base_url: Base URL of the forum
            platform: Platform identifier (e.g., 'vbulletin', 'phpbb')
        """
        self.base_url = base_url.rstrip('/')
        self.platform = platform
        self.session = None
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
    
    @abstractmethod
    def extract_topic_info(self, soup: BeautifulSoup, url: str) -> ForumTopic:
        """
        Extract topic information from the page.
        
        Args:
            soup: BeautifulSoup object of the page
            url: URL of the page
            
        Returns:
            ForumTopic: Extracted topic information
        """
        pass
    
    @abstractmethod
    def extract_posts(self, soup: BeautifulSoup) -> List[ForumPost]:
        """
        Extract posts from the page.
        
        Args:
            soup: BeautifulSoup object of the page
            
        Returns:
            List[ForumPost]: List of extracted posts
        """
        pass
    
    @abstractmethod
    def get_pagination_info(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """
        Get pagination information from the page.
        
        Args:
            soup: BeautifulSoup object of the page
            
        Returns:
            Dict: Pagination information including current page, total pages, etc.
        """
        pass
    
    @abstractmethod
    def get_next_page_url(self, soup: BeautifulSoup, current_url: str) -> Optional[str]:
        """
        Get the URL of the next page.
        
        Args:
            soup: BeautifulSoup object of the page
            current_url: URL of the current page
            
        Returns:
            Optional[str]: URL of the next page, or None if no next page
        """
        pass
    
    def clean_text(self, text: str) -> str:
        """
        Clean and normalize text content.
        
        Args:
            text: Raw text content
            
        Returns:
            str: Cleaned text
        """
        return clean_text(text)
    
    def parse_datetime(self, datetime_str: str) -> Optional[datetime]:
        """
        Parse datetime string into datetime object.
        
        Args:
            datetime_str: Datetime string to parse
            
        Returns:
            Optional[datetime]: Parsed datetime object, or None if parsing fails
        """
        return parse_datetime(datetime_str)
    
    def extract_text_from_element(self, element: Tag, selector: str = None) -> Optional[str]:
        """
        Extract text from an HTML element.
        
        Args:
            element: BeautifulSoup Tag element
            selector: CSS selector to find within the element
            
        Returns:
            Optional[str]: Extracted text, or None if not found
        """
        try:
            if selector:
                target = element.select_one(selector)
            else:
                target = element
            
            if target:
                text = target.get_text(strip=True)
                return self.clean_text(text)
            return None
        except Exception:
            return None
    
    def extract_attribute_from_element(self, element: Tag, selector: str, attribute: str) -> Optional[str]:
        """
        Extract an attribute from an HTML element.
        
        Args:
            element: BeautifulSoup Tag element
            selector: CSS selector to find within the element
            attribute: Attribute name to extract
            
        Returns:
            Optional[str]: Extracted attribute value, or None if not found
        """
        try:
            target = element.select_one(selector)
            if target and attribute in target.attrs:
                return target[attribute]
            return None
        except Exception:
            return None
    
    def extract_multiple_elements(self, soup: BeautifulSoup, selector: str) -> List[Tag]:
        """
        Extract multiple HTML elements using a CSS selector.
        
        Args:
            soup: BeautifulSoup object
            selector: CSS selector
            
        Returns:
            List[Tag]: List of matching elements
        """
        try:
            return soup.select(selector)
        except Exception:
            return []
    
    def extract_url_from_element(self, element: Tag, selector: str = None) -> Optional[str]:
        """
        Extract URL from an HTML element.
        
        Args:
            element: BeautifulSoup Tag element
            selector: CSS selector to find within the element
            
        Returns:
            Optional[str]: Extracted URL, or None if not found
        """
        try:
            if selector:
                target = element.select_one(selector)
            else:
                target = element
            
            if target and target.name == 'a' and 'href' in target.attrs:
                url = target['href']
                return urljoin(self.base_url, url)
            return None
        except Exception:
            return None
    
    def extract_number_from_text(self, text: str) -> Optional[int]:
        """
        Extract a number from text.
        
        Args:
            text: Text containing a number
            
        Returns:
            Optional[int]: Extracted number, or None if not found
        """
        try:
            if not text:
                return None
            
            # Find all numbers in the text
            numbers = re.findall(r'\d+', text)
            if numbers:
                return int(numbers[0])
            return None
        except Exception:
            return None
    
    def extract_post_id_from_element(self, element: Tag, selector: str = None) -> Optional[str]:
        """
        Extract post ID from an HTML element.
        
        Args:
            element: BeautifulSoup Tag element
            selector: CSS selector to find within the element
            
        Returns:
            Optional[str]: Extracted post ID, or None if not found
        """
        try:
            if selector:
                target = element.select_one(selector)
            else:
                target = element
            
            if not target:
                return None
            
            # Try to find ID in common attributes
            for attr in ['id', 'data-post-id', 'data-postid', 'postid']:
                if attr in target.attrs:
                    post_id = target[attr]
                    # Extract numeric part if needed
                    if isinstance(post_id, str):
                        numbers = re.findall(r'\d+', post_id)
                        if numbers:
                            return numbers[0]
                    return str(post_id)
            
            # Try to find ID in class names
            if 'class' in target.attrs:
                for class_name in target['class']:
                    numbers = re.findall(r'\d+', class_name)
                    if numbers:
                        return numbers[0]
            
            return None
        except Exception:
            return None
    
    def make_absolute_url(self, url: str) -> str:
        """
        Convert a relative URL to an absolute URL.
        
        Args:
            url: URL to convert
            
        Returns:
            str: Absolute URL
        """
        return urljoin(self.base_url, url)
    
    def is_valid_url(self, url: str) -> bool:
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
    
    def sanitize_filename(self, filename: str) -> str:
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
    
    def get_platform_specific_selectors(self) -> Dict[str, str]:
        """
        Get platform-specific CSS selectors.
        
        Returns:
            Dict[str, str]: Dictionary of selector names and their CSS selectors
        """
        # Default selectors - should be overridden by platform-specific extractors
        return {
            'posts': '.post, .message, .article',
            'post_content': '.content, .text, .body',
            'author': '.author, .user, .name',
            'timestamp': '.time, .date, .timestamp',
            'pagination': '.pagination, .nav, .pager'
        }
    
    def extract_with_fallback(self, soup: BeautifulSoup, selectors: List[str]) -> Optional[Tag]:
        """
        Extract an element using multiple selectors with fallback.
        
        Args:
            soup: BeautifulSoup object
            selectors: List of CSS selectors to try
            
        Returns:
            Optional[Tag]: First matching element, or None if none found
        """
        for selector in selectors:
            element = soup.select_one(selector)
            if element:
                return element
        return None