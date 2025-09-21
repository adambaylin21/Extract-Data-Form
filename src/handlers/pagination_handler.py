"""
Pagination handler for forum scraping.

This module provides functionality to handle pagination in forum topics,
including automatic detection of pagination patterns and navigation.
"""

import re
from typing import Optional, Dict, Any, List, Tuple
from urllib.parse import urljoin, urlparse, parse_qs
from bs4 import BeautifulSoup, Tag


class PaginationHandler:
    """
    Handles pagination detection and navigation for forum topics.
    """
    
    def __init__(self, base_url: str):
        """
        Initialize the pagination handler.
        
        Args:
            base_url: Base URL of the forum
        """
        self.base_url = base_url.rstrip('/')
        self.current_page = 1
        self.total_pages = 1
        self.next_page_url = None
        self.prev_page_url = None
    
    def analyze_pagination(self, soup: BeautifulSoup, current_url: str) -> Dict[str, Any]:
        """
        Analyze pagination information from the page.
        
        Args:
            soup: BeautifulSoup object of the page
            current_url: URL of the current page
            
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
            'pagination_type': None,
            'page_links': []
        }
        
        # Try different pagination detection methods
        methods = [
            self._detect_from_url_params,
            self._detect_from_pagination_elements,
            self._detect_from_page_numbers,
            self._detect_from_next_prev_links
        ]
        
        for method in methods:
            try:
                info = method(soup, current_url)
                if info and info.get('current_page'):
                    pagination_info.update(info)
                    break
            except Exception:
                continue
        
        # Update instance variables
        self.current_page = pagination_info['current_page']
        self.total_pages = pagination_info['total_pages']
        self.next_page_url = pagination_info['next_page_url']
        self.prev_page_url = pagination_info['prev_page_url']
        
        return pagination_info
    
    def _detect_from_url_params(self, soup: BeautifulSoup, current_url: str) -> Optional[Dict[str, Any]]:
        """
        Detect pagination from URL parameters.
        
        Args:
            soup: BeautifulSoup object of the page
            current_url: URL of the current page
            
        Returns:
            Optional[Dict]: Pagination information
        """
        try:
            parsed = urlparse(current_url)
            query_params = parse_qs(parsed.query)
            
            # Common page parameter names
            page_params = ['page', 'p', 'pg', 'start', 'offset']
            
            current_page = 1
            for param in page_params:
                if param in query_params:
                    try:
                        current_page = int(query_params[param][0])
                        break
                    except (ValueError, IndexError):
                        continue
            
            # Try to find total pages from the page content
            total_pages = self._extract_total_pages_from_content(soup)
            
            # Generate next and previous page URLs
            next_page_url = self._generate_page_url(current_url, current_page + 1)
            prev_page_url = self._generate_page_url(current_url, current_page - 1) if current_page > 1 else None
            
            return {
                'current_page': current_page,
                'total_pages': total_pages,
                'next_page_url': next_page_url,
                'prev_page_url': prev_page_url,
                'has_next': current_page < total_pages,
                'has_prev': current_page > 1,
                'pagination_type': 'url_params'
            }
        except Exception:
            return None
    
    def _detect_from_pagination_elements(self, soup: BeautifulSoup, current_url: str) -> Optional[Dict[str, Any]]:
        """
        Detect pagination from pagination elements.
        
        Args:
            soup: BeautifulSoup object of the page
            current_url: URL of the current page
            
        Returns:
            Optional[Dict]: Pagination information
        """
        try:
            # Common pagination selectors
            pagination_selectors = [
                '.pagination',
                '.pager',
                '.pageNav',
                '.pagenav',
                '.pagelinks',
                '.topic-pagination',
                '.thread-pagination',
                '[class*="pagination"]',
                '[class*="paging"]'
            ]
            
            pagination_element = None
            for selector in pagination_selectors:
                pagination_element = soup.select_one(selector)
                if pagination_element:
                    break
            
            if not pagination_element:
                return None
            
            # Extract page information
            current_page = self._extract_current_page_from_element(pagination_element)
            total_pages = self._extract_total_pages_from_element(pagination_element)
            
            # Find next and previous links
            next_page_url = self._extract_next_page_url(pagination_element, current_url)
            prev_page_url = self._extract_prev_page_url(pagination_element, current_url)
            
            return {
                'current_page': current_page,
                'total_pages': total_pages,
                'next_page_url': next_page_url,
                'prev_page_url': prev_page_url,
                'has_next': next_page_url is not None,
                'has_prev': prev_page_url is not None,
                'pagination_type': 'pagination_element'
            }
        except Exception:
            return None
    
    def _detect_from_page_numbers(self, soup: BeautifulSoup, current_url: str) -> Optional[Dict[str, Any]]:
        """
        Detect pagination from page numbers.
        
        Args:
            soup: BeautifulSoup object of the page
            current_url: URL of the current page
            
        Returns:
            Optional[Dict]: Pagination information
        """
        try:
            # Look for page number links
            page_link_selectors = [
                'a[href*="page="]',
                'a[href*="p="]',
                'a[href*="pg="]',
                '.page-numbers a',
                '.page-link',
                '[class*="page"] a'
            ]
            
            page_links = []
            for selector in page_link_selectors:
                links = soup.select(selector)
                if links:
                    page_links.extend(links)
            
            if not page_links:
                return None
            
            # Extract page numbers from links
            page_numbers = []
            for link in page_links:
                page_num = self._extract_page_number_from_link(link)
                if page_num:
                    page_numbers.append(page_num)
            
            if not page_numbers:
                return None
            
            # Determine current and total pages
            current_page = min(page_numbers)  # Assume first page is current
            total_pages = max(page_numbers)
            
            # Find next and previous page URLs
            next_page_url = None
            prev_page_url = None
            
            if current_page < total_pages:
                next_page_url = self._find_page_link_by_number(page_links, current_page + 1)
            
            if current_page > 1:
                prev_page_url = self._find_page_link_by_number(page_links, current_page - 1)
            
            return {
                'current_page': current_page,
                'total_pages': total_pages,
                'next_page_url': next_page_url,
                'prev_page_url': prev_page_url,
                'has_next': next_page_url is not None,
                'has_prev': prev_page_url is not None,
                'pagination_type': 'page_numbers'
            }
        except Exception:
            return None
    
    def _detect_from_next_prev_links(self, soup: BeautifulSoup, current_url: str) -> Optional[Dict[str, Any]]:
        """
        Detect pagination from next/previous links.
        
        Args:
            soup: BeautifulSoup object of the page
            current_url: URL of the current page
            
        Returns:
            Optional[Dict]: Pagination information
        """
        try:
            # Look for next/previous links
            next_selectors = [
                'a[href*="next"]',
                'a[href*="Next"]',
                '.next',
                '.next-page',
                '[rel="next"]',
                'a:contains("Next")',
                'a:contains("»")'
            ]
            
            prev_selectors = [
                'a[href*="prev"]',
                'a[href*="Prev"]',
                '.prev',
                '.prev-page',
                '[rel="prev"]',
                'a:contains("Previous")',
                'a:contains("«")'
            ]
            
            next_link = None
            for selector in next_selectors:
                next_link = soup.select_one(selector)
                if next_link:
                    break
            
            prev_link = None
            for selector in prev_selectors:
                prev_link = soup.select_one(selector)
                if prev_link:
                    break
            
            # Extract URLs
            next_page_url = self._extract_url_from_element(next_link) if next_link else None
            prev_page_url = self._extract_url_from_element(prev_link) if prev_link else None
            
            # Try to determine current page from URL
            current_page = self._extract_page_number_from_url(current_url) or 1
            
            return {
                'current_page': current_page,
                'total_pages': current_page + 1 if next_page_url else current_page,
                'next_page_url': next_page_url,
                'prev_page_url': prev_page_url,
                'has_next': next_page_url is not None,
                'has_prev': prev_page_url is not None,
                'pagination_type': 'next_prev_links'
            }
        except Exception:
            return None
    
    def _extract_total_pages_from_content(self, soup: BeautifulSoup) -> int:
        """
        Extract total pages from page content.
        
        Args:
            soup: BeautifulSoup object of the page
            
        Returns:
            int: Total number of pages
        """
        try:
            # Look for total page indicators
            total_page_selectors = [
                '.total-pages',
                '.page-count',
                '.page-info',
                '.pagination-info',
                '[class*="total"]',
                '[class*="count"]'
            ]
            
            for selector in total_page_selectors:
                element = soup.select_one(selector)
                if element:
                    text = element.get_text(strip=True)
                    # Extract numbers from text
                    numbers = re.findall(r'\d+', text)
                    if numbers:
                        return int(numbers[-1])  # Usually the last number is the total
            
            # Look for page numbers in pagination
            page_numbers = self._extract_all_page_numbers(soup)
            if page_numbers:
                return max(page_numbers)
            
            return 1
        except Exception:
            return 1
    
    def _extract_current_page_from_element(self, pagination_element: Tag) -> int:
        """
        Extract current page number from pagination element.
        
        Args:
            pagination_element: Pagination element
            
        Returns:
            int: Current page number
        """
        try:
            # Look for current/active page indicators
            current_selectors = [
                '.active',
                '.current',
                '.selected',
                '[class*="active"]',
                '[class*="current"]',
                '[class*="selected"]'
            ]
            
            for selector in current_selectors:
                element = pagination_element.select_one(selector)
                if element:
                    text = element.get_text(strip=True)
                    numbers = re.findall(r'\d+', text)
                    if numbers:
                        return int(numbers[0])
            
            # Try to extract from the element's text
            text = pagination_element.get_text(strip=True)
            numbers = re.findall(r'\d+', text)
            if numbers:
                return int(numbers[0])
            
            return 1
        except Exception:
            return 1
    
    def _extract_total_pages_from_element(self, pagination_element: Tag) -> int:
        """
        Extract total pages from pagination element.
        
        Args:
            pagination_element: Pagination element
            
        Returns:
            int: Total number of pages
        """
        try:
            # Extract all page numbers from the element
            page_numbers = []
            links = pagination_element.select('a')
            for link in links:
                page_num = self._extract_page_number_from_link(link)
                if page_num:
                    page_numbers.append(page_num)
            
            if page_numbers:
                return max(page_numbers)
            
            # Try to find total page text
            text = pagination_element.get_text(strip=True)
            numbers = re.findall(r'\d+', text)
            if numbers and len(numbers) > 1:
                return int(numbers[-1])
            
            return 1
        except Exception:
            return 1
    
    def _extract_next_page_url(self, pagination_element: Tag, current_url: str) -> Optional[str]:
        """
        Extract next page URL from pagination element.
        
        Args:
            pagination_element: Pagination element
            current_url: Current page URL
            
        Returns:
            Optional[str]: Next page URL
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
                'a:contains("»")'
            ]
            
            for selector in next_selectors:
                element = pagination_element.select_one(selector)
                if element:
                    return self._extract_url_from_element(element)
            
            # Try to find the next page number link
            current_page = self._extract_current_page_from_element(pagination_element)
            next_page_num = current_page + 1
            
            # Look for link with next page number
            links = pagination_element.select('a')
            for link in links:
                page_num = self._extract_page_number_from_link(link)
                if page_num == next_page_num:
                    return self._extract_url_from_element(link)
            
            return None
        except Exception:
            return None
    
    def _extract_prev_page_url(self, pagination_element: Tag, current_url: str) -> Optional[str]:
        """
        Extract previous page URL from pagination element.
        
        Args:
            pagination_element: Pagination element
            current_url: Current page URL
            
        Returns:
            Optional[str]: Previous page URL
        """
        try:
            # Look for previous page links
            prev_selectors = [
                'a[href*="prev"]',
                'a[href*="Prev"]',
                '.prev',
                '.prev-page',
                '[rel="prev"]',
                'a:contains("Previous")',
                'a:contains("«")'
            ]
            
            for selector in prev_selectors:
                element = pagination_element.select_one(selector)
                if element:
                    return self._extract_url_from_element(element)
            
            # Try to find the previous page number link
            current_page = self._extract_current_page_from_element(pagination_element)
            prev_page_num = current_page - 1
            
            if prev_page_num < 1:
                return None
            
            # Look for link with previous page number
            links = pagination_element.select('a')
            for link in links:
                page_num = self._extract_page_number_from_link(link)
                if page_num == prev_page_num:
                    return self._extract_url_from_element(link)
            
            return None
        except Exception:
            return None
    
    def _extract_page_number_from_link(self, link: Tag) -> Optional[int]:
        """
        Extract page number from a link element.
        
        Args:
            link: Link element
            
        Returns:
            Optional[int]: Page number
        """
        try:
            # Try to extract from URL
            href = link.get('href', '')
            page_num = self._extract_page_number_from_url(href)
            if page_num:
                return page_num
            
            # Try to extract from text
            text = link.get_text(strip=True)
            numbers = re.findall(r'\d+', text)
            if numbers:
                return int(numbers[0])
            
            return None
        except Exception:
            return None
    
    def _extract_page_number_from_url(self, url: str) -> Optional[int]:
        """
        Extract page number from URL.
        
        Args:
            url: URL to extract page number from
            
        Returns:
            Optional[int]: Page number
        """
        try:
            parsed = urlparse(url)
            query_params = parse_qs(parsed.query)
            
            # Common page parameter names
            page_params = ['page', 'p', 'pg', 'start', 'offset']
            
            for param in page_params:
                if param in query_params:
                    try:
                        return int(query_params[param][0])
                    except (ValueError, IndexError):
                        continue
            
            # Try to extract from path
            path = parsed.path
            numbers = re.findall(r'\d+', path)
            if numbers:
                return int(numbers[-1])
            
            return None
        except Exception:
            return None
    
    def _extract_all_page_numbers(self, soup: BeautifulSoup) -> List[int]:
        """
        Extract all page numbers from the page.
        
        Args:
            soup: BeautifulSoup object of the page
            
        Returns:
            List[int]: List of page numbers
        """
        try:
            page_numbers = []
            
            # Look for page number links
            page_link_selectors = [
                'a[href*="page="]',
                'a[href*="p="]',
                'a[href*="pg="]',
                '.page-numbers a',
                '.page-link',
                '[class*="page"] a'
            ]
            
            page_links = []
            for selector in page_link_selectors:
                links = soup.select(selector)
                if links:
                    page_links.extend(links)
            
            # Extract page numbers from links
            for link in page_links:
                page_num = self._extract_page_number_from_link(link)
                if page_num and page_num not in page_numbers:
                    page_numbers.append(page_num)
            
            return page_numbers
        except Exception:
            return []
    
    def _find_page_link_by_number(self, page_links: List[Tag], page_num: int) -> Optional[str]:
        """
        Find a page link by page number.
        
        Args:
            page_links: List of page link elements
            page_num: Page number to find
            
        Returns:
            Optional[str]: URL of the page link
        """
        try:
            for link in page_links:
                link_page_num = self._extract_page_number_from_link(link)
                if link_page_num == page_num:
                    return self._extract_url_from_element(link)
            return None
        except Exception:
            return None
    
    def _extract_url_from_element(self, element: Tag) -> Optional[str]:
        """
        Extract URL from an element.
        
        Args:
            element: Element to extract URL from
            
        Returns:
            Optional[str]: Extracted URL
        """
        try:
            if element and element.name == 'a' and 'href' in element.attrs:
                url = element['href']
                return urljoin(self.base_url, url)
            return None
        except Exception:
            return None
    
    def _generate_page_url(self, current_url: str, page_num: int) -> Optional[str]:
        """
        Generate a page URL for a given page number.
        
        Args:
            current_url: Current page URL
            page_num: Page number to generate URL for
            
        Returns:
            Optional[str]: Generated page URL
        """
        try:
            if page_num < 1:
                return None
            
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
            from urllib.parse import urlencode
            new_query = urlencode(query_params, doseq=True)
            new_url = parsed._replace(query=new_query).geturl()
            
            return new_url
        except Exception:
            return None
    
    def get_all_page_urls(self, soup: BeautifulSoup, current_url: str, max_pages: int = 100) -> List[str]:
        """
        Get all page URLs for a topic.
        
        Args:
            soup: BeautifulSoup object of the current page
            current_url: URL of the current page
            max_pages: Maximum number of pages to retrieve
            
        Returns:
            List[str]: List of all page URLs
        """
        try:
            pagination_info = self.analyze_pagination(soup, current_url)
            total_pages = min(pagination_info['total_pages'], max_pages)
            
            urls = [current_url]
            
            for page_num in range(2, total_pages + 1):
                page_url = self._generate_page_url(current_url, page_num)
                if page_url:
                    urls.append(page_url)
            
            return urls
        except Exception:
            return [current_url]