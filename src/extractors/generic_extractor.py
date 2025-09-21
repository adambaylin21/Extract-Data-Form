"""
Generic extractor for unknown forum platforms.

This module provides a generic extractor that can handle basic forum data extraction
from unknown or unsupported forum platforms.
"""

import re
from datetime import datetime
from typing import List, Optional, Dict, Any
from bs4 import BeautifulSoup, Tag

from .base_extractor import BaseExtractor
from ..models.forum_post import ForumPost
from ..models.forum_topic import ForumTopic
from ..utils.helpers import clean_text, parse_datetime


class GenericExtractor(BaseExtractor):
    """
    Generic extractor for unknown forum platforms.
    """
    
    def __init__(self, base_url: str, platform: str):
        """
        Initialize the generic extractor.
        
        Args:
            base_url: Base URL of the forum
            platform: Platform identifier
        """
        super().__init__(base_url, platform)
        self.platform = platform
    
    def extract_topic_info(self, soup: BeautifulSoup, url: str) -> ForumTopic:
        """
        Extract topic information from the page.
        
        Args:
            soup: BeautifulSoup object of the page
            url: URL of the page
            
        Returns:
            ForumTopic: Extracted topic information
        """
        try:
            # Extract topic title
            title = self._extract_title(soup)
            
            # Extract topic ID
            topic_id = self._extract_topic_id(soup, url)
            
            # Extract author
            author = self._extract_topic_author(soup)
            
            # Extract creation date
            created_at = self._extract_topic_date(soup)
            
            # Extract view and reply counts
            view_count = self._extract_view_count(soup)
            reply_count = self._extract_reply_count(soup)
            
            # Create ForumTopic object
            topic = ForumTopic(
                topic_id=topic_id,
                title=title,
                url=url,
                author=author,
                created_at=created_at,
                view_count=view_count,
                reply_count=reply_count,
                metadata={
                    'platform': self.platform,
                    'extractor': 'generic'
                }
            )
            
            return topic
            
        except Exception as e:
            # Return a basic topic object if extraction fails
            return ForumTopic(
                topic_id="unknown",
                title="Unknown Topic",
                url=url,
                author="Unknown",
                created_at=datetime.now(),
                metadata={
                    'platform': self.platform,
                    'extractor': 'generic',
                    'error': str(e)
                }
            )
    
    def extract_posts(self, soup: BeautifulSoup) -> List[ForumPost]:
        """
        Extract posts from the page.
        
        Args:
            soup: BeautifulSoup object of the page
            
        Returns:
            List[ForumPost]: List of extracted posts
        """
        posts = []
        
        try:
            # Find post elements using various selectors
            post_elements = self._find_post_elements(soup)
            
            for i, post_element in enumerate(post_elements):
                try:
                    post = self._extract_post_from_element(post_element, i + 1)
                    if post:
                        posts.append(post)
                except Exception as e:
                    # Skip posts that can't be extracted
                    continue
            
        except Exception as e:
            # Return empty list if extraction fails
            pass
        
        return posts
    
    def get_pagination_info(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """
        Get pagination information from the page.
        
        Args:
            soup: BeautifulSoup object of the page
            
        Returns:
            Dict: Pagination information
        """
        pagination_info = {
            'current_page': 1,
            'total_pages': 1,
            'next_page_url': None,
            'prev_page_url': None,
            'has_next': False,
            'has_prev': False,
            'pagination_type': None
        }
        
        try:
            # Try to extract current page number
            current_page = self._extract_current_page(soup)
            if current_page:
                pagination_info['current_page'] = current_page
            
            # Try to extract total pages
            total_pages = self._extract_total_pages(soup)
            if total_pages:
                pagination_info['total_pages'] = total_pages
            
            # Update pagination flags
            pagination_info['has_next'] = pagination_info['current_page'] < pagination_info['total_pages']
            pagination_info['has_prev'] = pagination_info['current_page'] > 1
            
        except Exception:
            pass
        
        return pagination_info
    
    def get_next_page_url(self, soup: BeautifulSoup, current_url: str) -> Optional[str]:
        """
        Get the URL of the next page.
        
        Args:
            soup: BeautifulSoup object of the page
            current_url: URL of the current page
            
        Returns:
            Optional[str]: URL of the next page, or None if no next page
        """
        try:
            # Look for next page links
            next_selectors = [
                'a[href*="next"]',
                'a[href*="Next"]',
                '.next',
                '.next-page',
                '[rel="next"]',
                'a:contains("Next")',
                'a:contains("»")',
                'a:contains(">")'
            ]
            
            for selector in next_selectors:
                next_link = soup.select_one(selector)
                if next_link:
                    return self.extract_url_from_element(next_link)
            
            # Try to generate next page URL
            current_page = self._extract_current_page(soup)
            if current_page:
                return self._generate_page_url(current_url, current_page + 1)
            
            return None
            
        except Exception:
            return None
    
    def _extract_title(self, soup: BeautifulSoup) -> str:
        """Extract topic title from the page."""
        # Try various title selectors
        title_selectors = [
            'h1',
            '.thread-title',
            '.topic-title',
            '.title',
            '.subject',
            'title'
        ]
        
        for selector in title_selectors:
            element = soup.select_one(selector)
            if element:
                title = self.extract_text_from_element(element)
                if title and len(title) > 5:  # Reasonable title length
                    return title
        
        # Fallback to page title
        title_element = soup.find('title')
        if title_element:
            return self.extract_text_from_element(title_element)
        
        return "Unknown Topic"
    
    def _extract_topic_id(self, soup: BeautifulSoup, url: str) -> str:
        """Extract topic ID from the page or URL."""
        # Try to extract from URL first
        import re
        from urllib.parse import urlparse, parse_qs
        
        parsed = urlparse(url)
        path = parsed.path
        query = parse_qs(parsed.query)
        
        # Check common topic ID parameters
        for param in ['t', 'topic', 'thread', 'id']:
            if param in query:
                return str(query[param][0])
        
        # Extract numbers from path
        numbers = re.findall(r'\d+', path)
        if numbers:
            return numbers[-1]  # Usually the last number is the topic ID
        
        # Try to find in page content
        id_selectors = [
            '[data-topic-id]',
            '[data-thread-id]',
            '[id*="topic"]',
            '[id*="thread"]'
        ]
        
        for selector in id_selectors:
            element = soup.select_one(selector)
            if element:
                # Check for data attributes
                for attr in ['data-topic-id', 'data-thread-id', 'id']:
                    if attr in element.attrs:
                        value = element.attrs[attr]
                        numbers = re.findall(r'\d+', str(value))
                        if numbers:
                            return numbers[0]
        
        return "unknown"
    
    def _extract_topic_author(self, soup: BeautifulSoup) -> str:
        """Extract topic author from the page."""
        # Try various author selectors
        author_selectors = [
            '.author',
            '.username',
            '.user',
            '.poster',
            '.creator',
            '.topic-author',
            '.thread-author'
        ]
        
        for selector in author_selectors:
            element = soup.select_one(selector)
            if element:
                author = self.extract_text_from_element(element)
                if author and len(author) > 2:  # Reasonable username length
                    return author
        
        return "Unknown"
    
    def _extract_topic_date(self, soup: BeautifulSoup) -> Optional[datetime]:
        """Extract topic creation date from the page."""
        # Try various date selectors
        date_selectors = [
            '.date',
            '.time',
            '.timestamp',
            '.created',
            '.posted',
            '.topic-date',
            '.thread-date'
        ]
        
        for selector in date_selectors:
            element = soup.select_one(selector)
            if element:
                date_text = self.extract_text_from_element(element)
                if date_text:
                    parsed_date = self.parse_datetime(date_text)
                    if parsed_date:
                        return parsed_date
        
        return None
    
    def _extract_view_count(self, soup: BeautifulSoup) -> Optional[int]:
        """Extract view count from the page."""
        # Try various view count selectors
        view_selectors = [
            '.views',
            '.view-count',
            '.topic-views',
            '.thread-views'
        ]
        
        for selector in view_selectors:
            element = soup.select_one(selector)
            if element:
                text = self.extract_text_from_element(element)
                if text:
                    return self.extract_number_from_text(text)
        
        return None
    
    def _extract_reply_count(self, soup: BeautifulSoup) -> Optional[int]:
        """Extract reply count from the page."""
        # Try various reply count selectors
        reply_selectors = [
            '.replies',
            '.reply-count',
            '.topic-replies',
            '.thread-replies'
        ]
        
        for selector in reply_selectors:
            element = soup.select_one(selector)
            if element:
                text = self.extract_text_from_element(element)
                if text:
                    return self.extract_number_from_text(text)
        
        return None
    
    def _find_post_elements(self, soup: BeautifulSoup) -> List[Tag]:
        """Find post elements in the page."""
        # Try various post selectors
        post_selectors = [
            '.post',
            '.message',
            '.comment',
            'article',
            '.topic-post',
            '.thread-post',
            '[class*="post"]',
            '[class*="message"]',
            '[class*="comment"]'
        ]
        
        for selector in post_selectors:
            elements = soup.select(selector)
            if elements:
                return elements
        
        # Fallback: look for elements with post-like structure
        candidates = []
        for element in soup.find_all(['div', 'article', 'section']):
            # Check if element has post-like characteristics
            if self._is_likely_post_element(element):
                candidates.append(element)
        
        return candidates
    
    def _is_likely_post_element(self, element: Tag) -> bool:
        """Check if an element is likely a post element."""
        # Check for common post indicators
        text = element.get_text(strip=True)
        
        # Should have reasonable amount of text
        if len(text) < 50:
            return False
        
        # Should contain some content that looks like a post
        if not any(char in text for char in ['.', '!', '?', '\n']):
            return False
        
        # Check for common post class names
        if 'class' in element.attrs:
            classes = element.attrs['class']
            if any(indicator in ' '.join(classes).lower() for indicator in ['post', 'message', 'comment']):
                return True
        
        # Check for author-like elements within
        author_indicators = element.select('.author, .username, .user, .poster')
        if author_indicators:
            return True
        
        # Check for date-like elements within
        date_indicators = element.select('.date, .time, .timestamp')
        if date_indicators:
            return True
        
        return False
    
    def _extract_post_from_element(self, element: Tag, post_number: int) -> Optional[ForumPost]:
        """Extract a post from an element."""
        try:
            # Extract post ID
            post_id = self.extract_post_id_from_element(element)
            if not post_id:
                post_id = f"post_{post_number}"
            
            # Extract author
            author = self._extract_post_author(element)
            
            # Extract content
            content = self._extract_post_content(element)
            
            # Extract timestamp
            timestamp = self._extract_post_timestamp(element)
            
            # Create ForumPost object
            post = ForumPost(
                post_id=post_id,
                author=author,
                content=content,
                timestamp=timestamp,
                post_number=post_number,
                is_first_post=(post_number == 1)
            )
            
            return post
            
        except Exception:
            return None
    
    def _extract_post_author(self, element: Tag) -> str:
        """Extract post author from a post element."""
        # Try various author selectors within the post
        author_selectors = [
            '.author',
            '.username',
            '.user',
            '.poster',
            '.name',
            '.byline'
        ]
        
        for selector in author_selectors:
            author_element = element.select_one(selector)
            if author_element:
                author = self.extract_text_from_element(author_element)
                if author and len(author) > 2:
                    return author
        
        return "Unknown"
    
    def _extract_post_content(self, element: Tag) -> str:
        """Extract post content from a post element."""
        # Try various content selectors within the post
        content_selectors = [
            '.content',
            '.text',
            '.body',
            '.message',
            '.post-content',
            '.post-body',
            '.comment-content'
        ]
        
        for selector in content_selectors:
            content_element = element.select_one(selector)
            if content_element:
                content = self.extract_text_from_element(content_element)
                if content and len(content) > 10:
                    return content
        
        # Fallback: get all text from the element
        content = self.extract_text_from_element(element)
        if content and len(content) > 10:
            return content
        
        return "No content"
    
    def _extract_post_timestamp(self, element: Tag) -> Optional[datetime]:
        """Extract post timestamp from a post element."""
        # Try various timestamp selectors within the post
        timestamp_selectors = [
            '.date',
            '.time',
            '.timestamp',
            '.posted',
            '.created',
            '.post-date',
            '.post-time'
        ]
        
        for selector in timestamp_selectors:
            timestamp_element = element.select_one(selector)
            if timestamp_element:
                timestamp_text = self.extract_text_from_element(timestamp_element)
                if timestamp_text:
                    parsed_timestamp = self.parse_datetime(timestamp_text)
                    if parsed_timestamp:
                        return parsed_timestamp
        
        return None
    
    def _extract_current_page(self, soup: BeautifulSoup) -> Optional[int]:
        """Extract current page number from the page."""
        # Try various page number selectors
        page_selectors = [
            '.current',
            '.active',
            '.selected',
            '[class*="current"]',
            '[class*="active"]'
        ]
        
        for selector in page_selectors:
            element = soup.select_one(selector)
            if element:
                text = self.extract_text_from_element(element)
                if text:
                    return self.extract_number_from_text(text)
        
        # Try to extract from URL
        return None
    
    def _extract_total_pages(self, soup: BeautifulSoup) -> Optional[int]:
        """Extract total pages from the page."""
        # Try various total page selectors
        total_selectors = [
            '.total-pages',
            '.page-count',
            '.total',
            '.count'
        ]
        
        for selector in total_selectors:
            element = soup.select_one(selector)
            if element:
                text = self.extract_text_from_element(element)
                if text:
                    return self.extract_number_from_text(text)
        
        # Try to find the highest page number in pagination links
        page_links = soup.select('a[href*="page"], a[href*="p="]')
        max_page = 1
        
        for link in page_links:
            text = self.extract_text_from_element(link)
            if text:
                page_num = self.extract_number_from_text(text)
                if page_num and page_num > max_page:
                    max_page = page_num
        
        return max_page if max_page > 1 else None
    
    def _generate_page_url(self, current_url: str, page_num: int) -> Optional[str]:
        """Generate a page URL for a given page number."""
        try:
            from urllib.parse import urlparse, parse_qs, urlencode
            
            parsed = urlparse(current_url)
            query_params = parse_qs(parsed.query)
            
            # Add or update page parameter
            query_params['page'] = [str(page_num)]
            
            # Reconstruct URL
            new_query = urlencode(query_params, doseq=True)
            new_url = parsed._replace(query=new_query).geturl()
            
            return new_url
            
        except Exception:
            return None