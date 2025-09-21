"""
XenForo extractor for forum data extraction.

This module provides a XenForo-specific extractor for scraping forum data
from XenForo-based forums.
"""

import re
from datetime import datetime
from typing import List, Optional, Dict, Any
from bs4 import BeautifulSoup, Tag

from .base_extractor import BaseExtractor
from ..models.forum_post import ForumPost
from ..models.forum_topic import ForumTopic
from ..utils.helpers import clean_text, parse_datetime


class XenForoExtractor(BaseExtractor):
    """
    XenForo-specific extractor for forum data extraction.
    """
    
    def __init__(self, base_url: str, platform: str):
        """
        Initialize the XenForo extractor.
        
        Args:
            base_url: Base URL of the forum
            platform: Platform identifier
        """
        super().__init__(base_url, platform)
        self.platform = platform
        
        # XenForo-specific CSS selectors
        self.selectors = {
            'posts': 'article.message--post',
            'post_content': '.bbWrapper',
            'author': '.message-name .username',
            'timestamp': '.message-attribution-main .u-dt',
            'pagination': '.pageNavWrapper'
        }
    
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
            
            # If created_at is None, use current time as fallback
            if created_at is None:
                created_at = datetime.now()
            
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
                    'extractor': 'xenforo'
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
                    'extractor': 'xenforo',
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
            # Find post elements using XenForo-specific selectors
            post_elements = soup.select(self.selectors['posts'])
            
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
            # Try to extract pagination info using XenForo-specific selectors
            page_nav = soup.select_one(self.selectors['pagination'])
            if page_nav:
                # Extract current page
                current_page_el = page_nav.select_one('.currentPage, .current')
                if current_page_el:
                    current_page = self.extract_number_from_text(current_page_el.get_text())
                    if current_page:
                        pagination_info['current_page'] = current_page
                
                # Extract total pages
                page_links = page_nav.select('a[href*="page-"]')
                if page_links:
                    max_page = 1
                    for link in page_links:
                        page_num = self.extract_number_from_text(link.get_text())
                        if page_num and page_num > max_page:
                            max_page = page_num
                    pagination_info['total_pages'] = max_page
                
                # Extract next page URL
                next_link = page_nav.select_one('a[href*="page-"]:not(.currentPage):not(.current)')
                if next_link:
                    next_url = self.extract_url_from_element(next_link)
                    if next_url:
                        pagination_info['next_page_url'] = next_url
            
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
            # Look for next page link in pagination
            page_nav = soup.select_one(self.selectors['pagination'])
            if page_nav:
                next_link = page_nav.select_one('a[href*="page-"]:not(.currentPage):not(.current)')
                if next_link:
                    return self.extract_url_from_element(next_link)
            
            # Try to generate next page URL
            pagination_info = self.get_pagination_info(soup)
            if pagination_info['has_next']:
                current_page = pagination_info['current_page']
                return self._generate_page_url(current_url, current_page + 1)
            
            return None
            
        except Exception:
            return None
    
    def _extract_title(self, soup: BeautifulSoup) -> str:
        """Extract topic title from the page."""
        # Try XenForo-specific title selectors
        title_selectors = [
            'h1.p-title-value',
            '.p-title-value',
            'title',
            'h1.title',
            '.titleBar h1',
            '.titleBar .title',
            '#title h1',
            '.thread_title',
            '.discussion_title'
        ]
        
        for selector in title_selectors:
            element = soup.select_one(selector)
            if element:
                title = self.extract_text_from_element(element)
                if title and len(title) > 5:
                    return title
        
        # Fallback to page title
        title_element = soup.find('title')
        if title_element:
            title = self.extract_text_from_element(title_element)
            # Remove common prefixes from title
            title = re.sub(r'^.*?\|\s*', '', title)
            return title
        
        return "Unknown Topic"
    
    def _extract_topic_id(self, soup: BeautifulSoup, url: str) -> str:
        """Extract topic ID from the page or URL."""
        # Try to extract from URL first
        import re
        from urllib.parse import urlparse, parse_qs
        
        parsed = urlparse(url)
        path = parsed.path
        query = parse_qs(parsed.query)
        
        # Check for XenForo URL pattern: /threads/title.number/
        thread_match = re.search(r'/threads/.*?\.(\d+)', path)
        if thread_match:
            return thread_match.group(1)
        
        # Check for numeric ID in path
        numbers = re.findall(r'\d+', path)
        if numbers:
            return numbers[-1]
        
        # Try to find in page content
        id_selectors = [
            '[data-thread-id]',
            '[data-topic-id]',
            '[id*="thread"]',
            '[id*="topic"]'
        ]
        
        for selector in id_selectors:
            element = soup.select_one(selector)
            if element:
                for attr in ['data-thread-id', 'data-topic-id', 'id']:
                    if attr in element.attrs:
                        value = element.attrs[attr]
                        numbers = re.findall(r'\d+', str(value))
                        if numbers:
                            return numbers[0]
        
        return "unknown"
    
    def _extract_topic_author(self, soup: BeautifulSoup) -> str:
        """Extract topic author from the page."""
        # Try XenForo-specific author selectors
        author_selectors = [
            '.message-name .username',
            '.username',
            '.author',
            '.poster',
            '.threadAuthor',
            '.topicAuthor',
            '.opAuthor'
        ]
        
        for selector in author_selectors:
            element = soup.select_one(selector)
            if element:
                author = self.extract_text_from_element(element)
                if author and len(author) > 2:
                    return author
        
        return "Unknown"
    
    def _extract_topic_date(self, soup: BeautifulSoup) -> Optional[datetime]:
        """Extract topic creation date from the page."""
        # Try XenForo-specific date selectors
        date_selectors = [
            '.DateTime',
            '.datePermalink',
            '.threadDate',
            '.topicDate',
            '.publishDate'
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
        # Try XenForo-specific view count selectors
        view_selectors = [
            '.views',
            '.viewCount',
            '.threadViews',
            '.stats .views'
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
        # Try XenForo-specific reply count selectors
        reply_selectors = [
            '.replies',
            '.replyCount',
            '.threadReplies',
            '.stats .replies'
        ]
        
        for selector in reply_selectors:
            element = soup.select_one(selector)
            if element:
                text = self.extract_text_from_element(element)
                if text:
                    return self.extract_number_from_text(text)
        
        return None
    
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
            
            # If timestamp is None, use current time as fallback
            if timestamp is None:
                timestamp = datetime.now()
            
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
            
        except Exception as e:
            return None
    
    def _extract_post_author(self, element: Tag) -> str:
        """Extract post author from a post element."""
        # Try XenForo-specific author selectors within the post
        author_selectors = [
            '.message-name .username',
            '.username',
            '.messageAuthor',
            '.messageUserInfo .username'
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
        # Try XenForo-specific content selectors within the post
        content_selectors = [
            '.bbWrapper',
            '.messageContent',
            '.messageText',
            '.postContent',
            '.article'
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
        # Try XenForo-specific timestamp selectors within the post
        timestamp_selectors = [
            '.message-attribution-main .u-dt',
            '.DateTime',
            '.datePermalink',
            '.messageDate',
            '.postDate'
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
    
    def _generate_page_url(self, current_url: str, page_num: int) -> Optional[str]:
        """Generate a page URL for a given page number."""
        try:
            from urllib.parse import urlparse, parse_qs, urlencode
            
            parsed = urlparse(current_url)
            path = parsed.path
            
            # Handle XenForo URL pattern: /threads/title.number/page-N
            if '/threads/' in path:
                # Check if already has page number
                page_match = re.search(r'/page-(\d+)$', path)
                if page_match:
                    # Replace existing page number
                    new_path = re.sub(r'/page-\d+$', f'/page-{page_num}', path)
                else:
                    # Add page number
                    new_path = f"{path.rstrip('/')}/page-{page_num}"
                
                new_url = parsed._replace(path=new_path).geturl()
                return new_url
            
            # Fallback to query parameter
            query_params = parse_qs(parsed.query)
            query_params['page'] = [str(page_num)]
            new_query = urlencode(query_params, doseq=True)
            new_url = parsed._replace(query=new_query).geturl()
            
            return new_url
            
        except Exception:
            return None