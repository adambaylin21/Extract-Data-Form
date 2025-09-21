"""
Forum platform detection module.

This module provides functionality to automatically detect the type of forum platform
(e.g., vBulletin, phpBB, etc.) based on HTML structure and patterns.
"""

import re
from typing import Optional, Dict, Any, List
from urllib.parse import urlparse
from bs4 import BeautifulSoup


class ForumPlatform:
    """Enum-like class for different forum platforms."""
    VBulletin = "vbulletin"
    PhpBB = "phpbb"
    SMF = "smf"
    MyBB = "mybb"
    XenForo = "xenforo"
    Vanilla = "vanilla"
    Discourse = "discourse"
    Unknown = "unknown"


class ForumPlatformDetector:
    """
    Detects the type of forum platform based on HTML structure and patterns.
    """
    
    def __init__(self):
        """Initialize the platform detector with platform-specific patterns."""
        self.platform_patterns = {
            ForumPlatform.VBulletin: [
                r'vBulletin',
                r'vbseo',
                r'vbuletin',
                r'id="navbar"',
                r'class="navbar"',
                r'postcontainer',
                r'postbit',
                r'vbmenu_control',
                r'vbmenu_popup',
                r'vbulletin\.js'
            ],
            ForumPlatform.PhpBB: [
                r'phpBB',
                r'phpbb',
                r'postprofile',
                r'postbody',
                r'forumtitle',
                r'topictitle',
                r'phpbb\.js',
                r'search\.php',
                r'viewforum\.php',
                r'viewtopic\.php'
            ],
            ForumPlatform.SMF: [
                r'SMF',
                r'Simple Machines Forum',
                r'smf_logo',
                r'windowbg',
                r'tbg',
                r'catbg',
                r'titlebg',
                r'smf\.js'
            ],
            ForumPlatform.MyBB: [
                r'MyBB',
                r'mybb',
                r'trow1',
                r'trow2',
                r'post_content',
                r'author_avatar',
                r'mybb\.js',
                r'jscripts\/mybb'
            ],
            ForumPlatform.XenForo: [
                r'XenForo',
                r'xenforo',
                r'messageContent',
                r'messageUserInfo',
                r'nodeTitle',
                r'xenforo\.js',
                r'js\/xenforo'
            ],
            ForumPlatform.Vanilla: [
                r'Vanilla',
                r'vanilla',
                r'vanilla-',
                r'Discussion',
                r'Comment',
                r'vanilla\.js',
                r'vanilla\.css'
            ],
            ForumPlatform.Discourse: [
                r'Discourse',
                r'discourse',
                r'ember-view',
                r'topic-body',
                r'cooked',
                r'creator',
                r'discourse\.js',
                r'assets\/application'
            ]
        }
    
    def detect_platform(self, html_content: str, url: str = None) -> str:
        """
        Detect the forum platform based on HTML content and URL patterns.
        
        Args:
            html_content: HTML content of the forum page
            url: URL of the forum page (optional)
            
        Returns:
            str: Detected platform identifier
        """
        # First, try to detect from URL patterns
        if url:
            url_platform = self._detect_from_url(url)
            if url_platform != ForumPlatform.Unknown:
                return url_platform
        
        # Then, try to detect from HTML content
        return self._detect_from_html(html_content)
    
    def _detect_from_url(self, url: str) -> str:
        """
        Detect platform based on URL patterns.
        
        Args:
            url: URL of the forum page
            
        Returns:
            str: Detected platform identifier
        """
        parsed_url = urlparse(url.lower())
        path = parsed_url.path
        
        # Check for common URL patterns
        if 'showthread.php' in path or 'forumdisplay.php' in path:
            return ForumPlatform.VBulletin
        elif 'viewtopic.php' in path or 'viewforum.php' in path:
            return ForumPlatform.PhpBB
        elif 'index.php?action=' in path or 'index.php?board=' in path:
            return ForumPlatform.SMF
        elif 'showthread.php' in path or 'forumdisplay.php' in path:
            return ForumPlatform.MyBB
        elif 'threads/' in path or 'forums/' in path:
            return ForumPlatform.XenForo
        elif 'discussion/' in path or 'categories/' in path:
            return ForumPlatform.Vanilla
        elif 't/' in path or '/c/' in path:
            return ForumPlatform.Discourse
        
        return ForumPlatform.Unknown
    
    def _detect_from_html(self, html_content: str) -> str:
        """
        Detect platform based on HTML content patterns.
        
        Args:
            html_content: HTML content of the forum page
            
        Returns:
            str: Detected platform identifier
        """
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # Check meta tags
        meta_generator = soup.find('meta', attrs={'name': 'generator'})
        if meta_generator and meta_generator.get('content'):
            content = meta_generator.get('content').lower()
            for platform, patterns in self.platform_patterns.items():
                if any(re.search(pattern, content, re.IGNORECASE) for pattern in patterns):
                    return platform
        
        # Check page title
        title = soup.find('title')
        if title and title.text:
            title_text = title.text.lower()
            for platform, patterns in self.platform_patterns.items():
                if any(re.search(pattern, title_text, re.IGNORECASE) for pattern in patterns):
                    return platform
        
        # Check HTML content for patterns
        html_lower = html_content.lower()
        platform_scores = {}
        
        for platform, patterns in self.platform_patterns.items():
            score = 0
            for pattern in patterns:
                matches = re.findall(pattern, html_lower, re.IGNORECASE)
                score += len(matches)
            platform_scores[platform] = score
        
        # Return the platform with the highest score
        if platform_scores:
            best_platform = max(platform_scores, key=platform_scores.get)
            if platform_scores[best_platform] > 0:
                return best_platform
        
        return ForumPlatform.Unknown
    
    def get_platform_info(self, platform: str) -> Dict[str, Any]:
        """
        Get information about a detected platform.
        
        Args:
            platform: Platform identifier
            
        Returns:
            Dict: Platform information
        """
        platform_info = {
            ForumPlatform.VBulletin: {
                "name": "vBulletin",
                "description": "A commercial forum software",
                "common_patterns": ["showthread.php", "forumdisplay.php"],
                "selectors": {
                    "posts": ".postbit, .postcontainer",
                    "post_content": ".postcontent, .post_message",
                    "author": ".username, .postuser",
                    "timestamp": ".postdate, .posttime",
                    "pagination": ".pagination, .pagenav"
                }
            },
            ForumPlatform.PhpBB: {
                "name": "phpBB",
                "description": "A free and open-source forum software",
                "common_patterns": ["viewtopic.php", "viewforum.php"],
                "selectors": {
                    "posts": ".post, .postbody",
                    "post_content": ".content, .postbody",
                    "author": ".author, .postprofile",
                    "timestamp": ".posttime, .date",
                    "pagination": ".pagination, .pagination li"
                }
            },
            ForumPlatform.SMF: {
                "name": "Simple Machines Forum",
                "description": "A free and open-source forum software",
                "common_patterns": ["index.php?action=", "index.php?board="],
                "selectors": {
                    "posts": ".windowbg, .tbg",
                    "post_content": ".post, .inner",
                    "author": ".poster, .name",
                    "timestamp": ".keyinfo, .smalltext",
                    "pagination": ".pagelinks, .navigate_section"
                }
            },
            ForumPlatform.MyBB: {
                "name": "MyBB",
                "description": "A free and open-source forum software",
                "common_patterns": ["showthread.php", "forumdisplay.php"],
                "selectors": {
                    "posts": ".post_content, .post",
                    "post_content": ".post_body, .post_content",
                    "author": ".author, .post_author",
                    "timestamp": ".post_date, .post_time",
                    "pagination": ".pagination, .multipage"
                }
            },
            ForumPlatform.XenForo: {
                "name": "XenForo",
                "description": "A commercial forum software",
                "common_patterns": ["threads/", "forums/"],
                "selectors": {
                    "posts": ".message, .messageContent",
                    "post_content": ".messageContent, .messageText",
                    "author": ".author, .messageUserInfo",
                    "timestamp": ".DateTime, .datePermalink",
                    "pagination": ".PageNav, .pageNav"
                }
            },
            ForumPlatform.Vanilla: {
                "name": "Vanilla",
                "description": "A cloud-based forum software",
                "common_patterns": ["discussion/", "categories/"],
                "selectors": {
                    "posts": ".Comment, .Item-Body",
                    "post_content": ".Message, .Item-Body",
                    "author": ".Author, .Username",
                    "timestamp": ".Meta, .DateCreated",
                    "pagination": ".Pager, .PageNumbers"
                }
            },
            ForumPlatform.Discourse: {
                "name": "Discourse",
                "description": "A modern, open-source forum software",
                "common_patterns": ["t/", "/c/"],
                "selectors": {
                    "posts": ".topic-post, .post",
                    "post_content": ".cooked, .post-content",
                    "author": ".creator, .username",
                    "timestamp": ".post-time, .relative-date",
                    "pagination": ".topic-map, .topic-navigation"
                }
            },
            ForumPlatform.Unknown: {
                "name": "Unknown",
                "description": "Could not detect the forum platform",
                "common_patterns": [],
                "selectors": {
                    "posts": "article, .post, .message",
                    "post_content": ".content, .text, .body",
                    "author": ".author, .user, .name",
                    "timestamp": ".time, .date, .timestamp",
                    "pagination": ".pagination, .nav, .pager"
                }
            }
        }
        
        return platform_info.get(platform, platform_info[ForumPlatform.Unknown])