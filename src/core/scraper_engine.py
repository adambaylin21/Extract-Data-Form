"""
Core scraping engine for the forum scraper agent.

This module provides the main scraping functionality that coordinates between
different components to extract forum data.
"""

import time
import requests
from typing import Dict, Any, List, Optional, Union
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
from loguru import logger

from .platform_detector import ForumPlatformDetector, ForumPlatform
from ..handlers.pagination_handler import PaginationHandler
from ..models.forum_topic import ForumTopic
from ..models.forum_post import ForumPost
from ..utils.helpers import is_valid_url, make_absolute_url


class ScraperEngine:
    """
    Main scraping engine that coordinates forum data extraction.
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        """
        Initialize the scraper engine.
        
        Args:
            config: Configuration dictionary
        """
        self.config = config or {}
        self.session = requests.Session()
        self.platform_detector = ForumPlatformDetector()
        self.pagination_handler = None
        self.extractors = {}
        self.headers = {
            'User-Agent': self.config.get('user_agent', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'),
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
        }
        
        # Set up session headers
        self.session.headers.update(self.headers)
        
        # Set up rate limiting
        self.request_delay = self.config.get('request_delay', 1.0)
        self.max_retries = self.config.get('max_retries', 3)
        self.timeout = self.config.get('timeout', 30)
        
        # Set up scraping limits
        self.max_pages = self.config.get('max_pages', 100)
        self.max_posts_per_page = self.config.get('max_posts_per_page', 50)
        
        logger.info("Scraper engine initialized")
    
    def scrape_topic(self, url: str, max_pages: int = None) -> Optional[ForumTopic]:
        """
        Scrape a forum topic and return structured data.
        
        Args:
            url: URL of the forum topic to scrape
            max_pages: Maximum number of pages to scrape (overrides config)
            
        Returns:
            Optional[ForumTopic]: Scraped forum topic data
        """
        if not is_valid_url(url):
            logger.error(f"Invalid URL: {url}")
            return None
        
        max_pages = max_pages or self.max_pages
        
        try:
            logger.info(f"Starting to scrape topic: {url}")
            
            # Fetch the first page
            response = self._fetch_page(url)
            if not response:
                logger.error(f"Failed to fetch page: {url}")
                return None
            
            # Parse the page
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Detect the platform
            platform = self.platform_detector.detect_platform(response.text, url)
            logger.info(f"Detected platform: {platform}")
            
            # Initialize pagination handler
            self.pagination_handler = PaginationHandler(url)
            
            # Get the appropriate extractor
            extractor = self._get_extractor(platform, url)
            if not extractor:
                logger.error(f"No extractor available for platform: {platform}")
                return None
            
            # Extract topic information
            topic = extractor.extract_topic_info(soup, url)
            if not topic:
                logger.error("Failed to extract topic information")
                return None
            
            # Get pagination information
            pagination_info = self.pagination_handler.analyze_pagination(soup, url)
            logger.info(f"Pagination info: {pagination_info}")
            
            # Determine the number of pages to scrape
            total_pages = min(pagination_info['total_pages'], max_pages)
            logger.info(f"Total pages to scrape: {total_pages}")
            
            # Scrape all pages
            all_posts = []
            
            # Scrape the first page
            posts = extractor.extract_posts(soup)
            all_posts.extend(posts)
            logger.info(f"Extracted {len(posts)} posts from page 1")
            
            # Scrape remaining pages
            for page_num in range(2, total_pages + 1):
                next_page_url = self._get_next_page_url(pagination_info, url, page_num)
                if not next_page_url:
                    logger.warning(f"Could not get URL for page {page_num}")
                    break
                
                logger.info(f"Scraping page {page_num}: {next_page_url}")
                
                # Fetch the page
                page_response = self._fetch_page(next_page_url)
                if not page_response:
                    logger.warning(f"Failed to fetch page {page_num}")
                    continue
                
                # Parse the page
                page_soup = BeautifulSoup(page_response.text, 'html.parser')
                
                # Extract posts
                page_posts = extractor.extract_posts(page_soup)
                all_posts.extend(page_posts)
                logger.info(f"Extracted {len(page_posts)} posts from page {page_num}")
                
                # Update pagination info
                pagination_info = self.pagination_handler.analyze_pagination(page_soup, next_page_url)
                
                # Rate limiting
                time.sleep(self.request_delay)
            
            # Add all posts to the topic
            for post in all_posts:
                topic.add_post(post)
            
            logger.info(f"Successfully scraped topic with {len(all_posts)} posts")
            return topic
            
        except Exception as e:
            logger.error(f"Error scraping topic {url}: {str(e)}")
            return None
    
    def scrape_multiple_topics(self, urls: List[str], max_pages: int = None) -> List[ForumTopic]:
        """
        Scrape multiple forum topics.
        
        Args:
            urls: List of URLs to scrape
            max_pages: Maximum number of pages to scrape per topic
            
        Returns:
            List[ForumTopic]: List of scraped forum topics
        """
        topics = []
        
        for url in urls:
            logger.info(f"Processing URL {len(topics) + 1}/{len(urls)}: {url}")
            
            topic = self.scrape_topic(url, max_pages)
            if topic:
                topics.append(topic)
            else:
                logger.warning(f"Failed to scrape topic: {url}")
            
            # Rate limiting between topics
            time.sleep(self.request_delay * 2)
        
        logger.info(f"Successfully scraped {len(topics)} out of {len(urls)} topics")
        return topics
    
    def _fetch_page(self, url: str) -> Optional[requests.Response]:
        """
        Fetch a web page with retry logic.
        
        Args:
            url: URL to fetch
            
        Returns:
            Optional[requests.Response]: Response object or None if failed
        """
        for attempt in range(self.max_retries):
            try:
                logger.debug(f"Fetching page (attempt {attempt + 1}): {url}")
                
                response = self.session.get(url, timeout=self.timeout)
                response.raise_for_status()
                
                logger.debug(f"Successfully fetched page: {url}")
                return response
                
            except requests.exceptions.RequestException as e:
                logger.warning(f"Request failed (attempt {attempt + 1}): {str(e)}")
                
                if attempt < self.max_retries - 1:
                    # Exponential backoff
                    wait_time = (2 ** attempt) * self.request_delay
                    logger.info(f"Waiting {wait_time} seconds before retry...")
                    time.sleep(wait_time)
                else:
                    logger.error(f"Max retries exceeded for URL: {url}")
                    return None
        
        return None
    
    def _get_extractor(self, platform: str, url: str):
        """
        Get the appropriate extractor for the detected platform.
        
        Args:
            platform: Detected platform identifier
            url: URL of the forum
            
        Returns:
            Extractor instance or None if not available
        """
        # Import extractors dynamically to avoid circular imports
        try:
            if platform == ForumPlatform.VBulletin:
                from ..extractors.vbulletin_extractor import VBulletinExtractor
                return VBulletinExtractor(url, platform)
            elif platform == ForumPlatform.PhpBB:
                from ..extractors.phpbb_extractor import PhpBBExtractor
                return PhpBBExtractor(url, platform)
            elif platform == ForumPlatform.SMF:
                from ..extractors.smf_extractor import SMFExtractor
                return SMFExtractor(url, platform)
            elif platform == ForumPlatform.MyBB:
                from ..extractors.mybb_extractor import MyBBExtractor
                return MyBBExtractor(url, platform)
            elif platform == ForumPlatform.XenForo:
                from ..extractors.xenforo_extractor import XenForoExtractor
                return XenForoExtractor(url, platform)
            elif platform == ForumPlatform.Vanilla:
                from ..extractors.vanilla_extractor import VanillaExtractor
                return VanillaExtractor(url, platform)
            elif platform == ForumPlatform.Discourse:
                from ..extractors.discourse_extractor import DiscourseExtractor
                return DiscourseExtractor(url, platform)
            else:
                # Use generic extractor for unknown platforms
                from ..extractors.generic_extractor import GenericExtractor
                return GenericExtractor(url, platform)
        except ImportError as e:
            logger.error(f"Failed to import extractor for platform {platform}: {str(e)}")
            return None
    
    def _get_next_page_url(self, pagination_info: Dict[str, Any], current_url: str, page_num: int) -> Optional[str]:
        """
        Get the URL for the next page.
        
        Args:
            pagination_info: Pagination information dictionary
            current_url: Current page URL
            page_num: Page number to get URL for
            
        Returns:
            Optional[str]: URL for the next page
        """
        try:
            # Try to get from pagination info first
            if page_num == 2 and pagination_info.get('next_page_url'):
                return pagination_info['next_page_url']
            
            # Generate URL based on pagination type
            pagination_type = pagination_info.get('pagination_type')
            
            if pagination_type == 'url_params':
                return self._generate_page_url_from_params(current_url, page_num)
            elif pagination_type == 'pagination_element':
                return self._generate_page_url_from_pattern(current_url, page_num)
            else:
                # Try to generate a generic page URL
                return self._generate_page_url_generic(current_url, page_num)
                
        except Exception as e:
            logger.error(f"Error generating next page URL: {str(e)}")
            return None
    
    def _generate_page_url_from_params(self, current_url: str, page_num: int) -> Optional[str]:
        """
        Generate page URL from URL parameters.
        
        Args:
            current_url: Current page URL
            page_num: Page number to generate URL for
            
        Returns:
            Optional[str]: Generated page URL
        """
        try:
            from urllib.parse import urlparse, parse_qs, urlencode
            
            parsed = urlparse(current_url)
            query_params = parse_qs(parsed.query)
            
            # Common page parameter names
            page_params = ['page', 'p', 'pg', 'start', 'offset']
            
            # Find existing page parameter
            page_param = None
            for param in page_params:
                if param in query_params:
                    page_param = param
                    break
            
            if page_param:
                # Update existing page parameter
                query_params[page_param] = [str(page_num)]
            else:
                # Add new page parameter
                query_params['page'] = [str(page_num)]
            
            # Reconstruct URL
            new_query = urlencode(query_params, doseq=True)
            new_url = parsed._replace(query=new_query).geturl()
            
            return new_url
        except Exception as e:
            logger.error(f"Error generating page URL from params: {str(e)}")
            return None
    
    def _generate_page_url_from_pattern(self, current_url: str, page_num: int) -> Optional[str]:
        """
        Generate page URL from common patterns.
        
        Args:
            current_url: Current page URL
            page_num: Page number to generate URL for
            
        Returns:
            Optional[str]: Generated page URL
        """
        try:
            # Common patterns for different platforms
            patterns = [
                # URL with page parameter
                current_url.replace('page=1', f'page={page_num}'),
                current_url.replace('p=1', f'p={page_num}'),
                current_url.replace('pg=1', f'pg={page_num}'),
                
                # URL with page number in path
                current_url.replace('/page-1', f'/page-{page_num}'),
                current_url.replace('/page/1', f'/page/{page_num}'),
                current_url.replace('/p/1', f'/p/{page_num}'),
                
                # URL with page number at end
                f"{current_url.rstrip('/')}/page-{page_num}",
                f"{current_url.rstrip('/')}/page/{page_num}",
                f"{current_url.rstrip('/')}/p/{page_num}",
            ]
            
            # Check if any pattern matches the URL structure
            for pattern in patterns:
                if pattern != current_url:
                    return pattern
            
            return None
        except Exception as e:
            logger.error(f"Error generating page URL from pattern: {str(e)}")
            return None
    
    def _generate_page_url_generic(self, current_url: str, page_num: int) -> Optional[str]:
        """
        Generate a generic page URL.
        
        Args:
            current_url: Current page URL
            page_num: Page number to generate URL for
            
        Returns:
            Optional[str]: Generated page URL
        """
        try:
            # Try to add page parameter
            if '?' in current_url:
                return f"{current_url}&page={page_num}"
            else:
                return f"{current_url}?page={page_num}"
        except Exception as e:
            logger.error(f"Error generating generic page URL: {str(e)}")
            return None
    
    def set_session_cookies(self, cookies: Dict[str, str]) -> None:
        """
        Set session cookies for authenticated access.
        
        Args:
            cookies: Dictionary of cookie name-value pairs
        """
        try:
            for name, value in cookies.items():
                self.session.cookies.set(name, value)
            logger.info(f"Set {len(cookies)} session cookies")
        except Exception as e:
            logger.error(f"Error setting session cookies: {str(e)}")
    
    def set_custom_headers(self, headers: Dict[str, str]) -> None:
        """
        Set custom headers for requests.
        
        Args:
            headers: Dictionary of header name-value pairs
        """
        try:
            self.headers.update(headers)
            self.session.headers.update(headers)
            logger.info(f"Updated request headers")
        except Exception as e:
            logger.error(f"Error setting custom headers: {str(e)}")
    
    def get_session_info(self) -> Dict[str, Any]:
        """
        Get information about the current session.
        
        Returns:
            Dict[str, Any]: Session information
        """
        return {
            'headers': dict(self.session.headers),
            'cookies': dict(self.session.cookies.get_dict()),
            'timeout': self.timeout,
            'max_retries': self.max_retries,
            'request_delay': self.request_delay,
            'max_pages': self.max_pages,
            'max_posts_per_page': self.max_posts_per_page
        }
    
    def close(self) -> None:
        """
        Close the scraper engine and clean up resources.
        """
        try:
            self.session.close()
            logger.info("Scraper engine closed")
        except Exception as e:
            logger.error(f"Error closing scraper engine: {str(e)}")