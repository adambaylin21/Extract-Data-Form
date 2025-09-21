"""
Main interface for the Forum Scraper Agent.

This module provides the main entry point for the forum scraper application,
including command-line interface and configuration management.
"""

import os
import sys
import json
import click
import yaml
from pathlib import Path
from typing import Dict, Any, List, Optional
from loguru import logger
from dotenv import load_dotenv

from .core.scraper_engine import ScraperEngine
from .core.platform_detector import ForumPlatform
from .output.json_formatter import JSONFormatter
from .utils.helpers import is_valid_url


class ForumScraperAgent:
    """
    Main agent class that coordinates the forum scraping process.
    """
    
    def __init__(self, config_path: str = None):
        """
        Initialize the forum scraper agent.
        
        Args:
            config_path: Path to configuration file
        """
        # Load environment variables
        load_dotenv()
        
        # Load configuration
        self.config = self._load_config(config_path)
        
        # Set up logging
        self._setup_logging()
        
        # Initialize components
        self.scraper_engine = ScraperEngine(self.config.get('scraper', {}))
        self.json_formatter = JSONFormatter(
            output_dir=self.config.get('output', {}).get('directory', 'output'),
            config=self.config.get('output', {})
        )
        
        logger.info("Forum Scraper Agent initialized")
    
    def _load_config(self, config_path: str = None) -> Dict[str, Any]:
        """
        Load configuration from file and environment variables.
        
        Args:
            config_path: Path to configuration file
            
        Returns:
            Dict[str, Any]: Configuration dictionary
        """
        config = {}
        
        # Default configuration
        default_config = {
            'scraper': {
                'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
                'request_delay': 1.0,
                'max_retries': 3,
                'timeout': 30,
                'max_pages': 100,
                'max_posts_per_page': 50
            },
            'output': {
                'directory': 'output',
                'json_indent': 2,
                'separate_files': True,
                'include_metadata': True,
                'pretty_print': True
            },
            'logging': {
                'level': 'INFO',
                'file': 'forum_scraper.log',
                'format': '{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}'
            }
        }
        
        # Try to load from config file
        if config_path and os.path.exists(config_path):
            try:
                with open(config_path, 'r', encoding='utf-8') as f:
                    if config_path.endswith('.json'):
                        file_config = json.load(f)
                    else:
                        file_config = yaml.safe_load(f)
                
                # Merge with default config
                config.update(file_config)
                logger.info(f"Configuration loaded from: {config_path}")
            except Exception as e:
                logger.error(f"Error loading configuration file: {str(e)}")
        
        # Override with environment variables
        env_overrides = {
            'SCRAPER_USER_AGENT': ('scraper', 'user_agent'),
            'SCRAPER_REQUEST_DELAY': ('scraper', 'request_delay'),
            'SCRAPER_MAX_RETRIES': ('scraper', 'max_retries'),
            'SCRAPER_TIMEOUT': ('scraper', 'timeout'),
            'SCRAPER_MAX_PAGES': ('scraper', 'max_pages'),
            'OUTPUT_DIRECTORY': ('output', 'directory'),
            'LOGGING_LEVEL': ('logging', 'level'),
        }
        
        for env_var, (section, key) in env_overrides.items():
            value = os.getenv(env_var)
            if value:
                # Convert to appropriate type
                if key in ['request_delay', 'max_retries', 'timeout', 'max_pages']:
                    try:
                        value = float(value) if key == 'request_delay' else int(value)
                    except ValueError:
                        continue
                
                if section not in config:
                    config[section] = {}
                config[section][key] = value
        
        # Merge with default config
        def merge_dicts(default, override):
            result = default.copy()
            for key, value in override.items():
                if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                    result[key] = merge_dicts(result[key], value)
                else:
                    result[key] = value
            return result
        
        return merge_dicts(default_config, config)
    
    def _setup_logging(self) -> None:
        """
        Set up logging configuration.
        """
        # Remove default logger
        logger.remove()
        
        # Get logging configuration
        log_config = self.config.get('logging', {})
        log_level = log_config.get('level', 'INFO')
        log_file = log_config.get('file')
        log_format = log_config.get('format', '{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}')
        
        # Add console logger
        logger.add(sys.stderr, level=log_level, format=log_format)
        
        # Add file logger if specified
        if log_file:
            logger.add(log_file, level=log_level, format=log_format, rotation='10 MB')
    
    def scrape_topic(self, url: str, max_pages: int = None, output_file: str = None) -> Optional[str]:
        """
        Scrape a single forum topic.
        
        Args:
            url: URL of the forum topic
            max_pages: Maximum number of pages to scrape
            output_file: Optional output filename
            
        Returns:
            Optional[str]: Path to the output file
        """
        if not is_valid_url(url):
            logger.error(f"Invalid URL: {url}")
            return None
        
        try:
            logger.info(f"Starting to scrape topic: {url}")
            
            # Scrape the topic
            topic = self.scraper_engine.scrape_topic(url, max_pages)
            
            if not topic:
                logger.error("Failed to scrape topic")
                return None
            
            # Save to JSON
            output_path = self.json_formatter.save_topic(topic, output_file)
            
            logger.info(f"Successfully scraped and saved topic: {output_path}")
            return output_path
            
        except Exception as e:
            logger.error(f"Error scraping topic: {str(e)}")
            return None
    
    def scrape_topics(self, urls: List[str], max_pages: int = None, output_file: str = None, separate_files: bool = None) -> Optional[List[str]]:
        """
        Scrape multiple forum topics.
        
        Args:
            urls: List of URLs to scrape
            max_pages: Maximum number of pages to scrape per topic
            output_file: Optional output filename
            separate_files: Whether to save topics in separate files
            
        Returns:
            Optional[List[str]]: List of paths to output files
        """
        if not urls:
            logger.error("No URLs provided")
            return None
        
        # Validate URLs
        valid_urls = [url for url in urls if is_valid_url(url)]
        if len(valid_urls) != len(urls):
            logger.warning(f"Filtered out {len(urls) - len(valid_urls)} invalid URLs")
        
        if not valid_urls:
            logger.error("No valid URLs provided")
            return None
        
        try:
            logger.info(f"Starting to scrape {len(valid_urls)} topics")
            
            # Scrape topics
            topics = self.scraper_engine.scrape_multiple_topics(valid_urls, max_pages)
            
            if not topics:
                logger.error("Failed to scrape any topics")
                return None
            
            # Determine output mode
            if separate_files is None:
                separate_files = self.config.get('output', {}).get('separate_files', True)
            
            # Save to JSON
            if separate_files:
                output_paths = self.json_formatter.save_topics_separate(topics)
            else:
                output_paths = [self.json_formatter.save_topics(topics, output_file)]
            
            logger.info(f"Successfully scraped and saved {len(topics)} topics")
            return output_paths
            
        except Exception as e:
            logger.error(f"Error scraping topics: {str(e)}")
            return None
    
    def detect_platform(self, url: str) -> Optional[str]:
        """
        Detect the platform of a forum URL.
        
        Args:
            url: URL to detect platform for
            
        Returns:
            Optional[str]: Detected platform name
        """
        if not is_valid_url(url):
            logger.error(f"Invalid URL: {url}")
            return None
        
        try:
            # Fetch the page
            response = self.scraper_engine._fetch_page(url)
            if not response:
                logger.error(f"Failed to fetch page: {url}")
                return None
            
            # Detect platform
            platform = self.scraper_engine.platform_detector.detect_platform(response.text, url)
            platform_info = self.scraper_engine.platform_detector.get_platform_info(platform)
            
            logger.info(f"Detected platform: {platform_info['name']} ({platform})")
            return platform
            
        except Exception as e:
            logger.error(f"Error detecting platform: {str(e)}")
            return None
    
    def get_config(self) -> Dict[str, Any]:
        """
        Get the current configuration.
        
        Returns:
            Dict[str, Any]: Current configuration
        """
        return self.config
    
    def get_session_info(self) -> Dict[str, Any]:
        """
        Get information about the current session.
        
        Returns:
            Dict[str, Any]: Session information
        """
        return self.scraper_engine.get_session_info()
    
    def set_session_cookies(self, cookies: Dict[str, str]) -> None:
        """
        Set session cookies for authenticated access.
        
        Args:
            cookies: Dictionary of cookie name-value pairs
        """
        self.scraper_engine.set_session_cookies(cookies)
        logger.info("Session cookies set")
    
    def close(self) -> None:
        """
        Close the agent and clean up resources.
        """
        try:
            self.scraper_engine.close()
            logger.info("Forum Scraper Agent closed")
        except Exception as e:
            logger.error(f"Error closing agent: {str(e)}")


# Command-line interface
@click.group()
@click.option('--config', '-c', help='Path to configuration file')
@click.option('--verbose', '-v', is_flag=True, help='Enable verbose logging')
@click.pass_context
def cli(ctx, config, verbose):
    """Forum Scraper Agent - AI-powered forum data collection tool."""
    ctx.ensure_object(dict)
    
    # Initialize agent
    agent = ForumScraperAgent(config)
    
    # Set verbose logging if requested
    if verbose:
        logger.remove()
        logger.add(sys.stderr, level='DEBUG')
    
    ctx.obj['agent'] = agent


@cli.command()
@click.argument('url')
@click.option('--max-pages', '-m', type=int, help='Maximum number of pages to scrape')
@click.option('--output', '-o', help='Output filename')
@click.pass_context
def scrape_topic(ctx, url, max_pages, output):
    """Scrape a single forum topic."""
    agent = ctx.obj['agent']
    
    result = agent.scrape_topic(url, max_pages, output)
    if result:
        click.echo(f"Topic scraped and saved to: {result}")
    else:
        click.echo("Failed to scrape topic", err=True)
        sys.exit(1)


@cli.command()
@click.argument('urls', nargs=-1, required=True)
@click.option('--max-pages', '-m', type=int, help='Maximum number of pages to scrape per topic')
@click.option('--output', '-o', help='Output filename')
@click.option('--separate/--combined', default=None, help='Save topics in separate files or combined')
@click.pass_context
def scrape_topics(ctx, urls, max_pages, output, separate):
    """Scrape multiple forum topics."""
    agent = ctx.obj['agent']
    
    result = agent.scrape_topics(list(urls), max_pages, output, separate)
    if result:
        click.echo(f"Successfully scraped {len(result)} topics:")
        for path in result:
            click.echo(f"  - {path}")
    else:
        click.echo("Failed to scrape topics", err=True)
        sys.exit(1)


@cli.command()
@click.argument('url')
@click.pass_context
def detect(ctx, url):
    """Detect the platform of a forum URL."""
    agent = ctx.obj['agent']
    
    platform = agent.detect_platform(url)
    if platform:
        platform_info = agent.scraper_engine.platform_detector.get_platform_info(platform)
        click.echo(f"Detected platform: {platform_info['name']} ({platform})")
        click.echo(f"Description: {platform_info['description']}")
    else:
        click.echo("Failed to detect platform", err=True)
        sys.exit(1)


@cli.command()
@click.pass_context
def config(ctx):
    """Show current configuration."""
    agent = ctx.obj['agent']
    
    config = agent.get_config()
    click.echo(yaml.dump(config, default_flow_style=False))


@cli.command()
@click.pass_context
def session(ctx):
    """Show current session information."""
    agent = ctx.obj['agent']
    
    session_info = agent.get_session_info()
    click.echo(yaml.dump(session_info, default_flow_style=False))


@cli.command()
@click.argument('cookies_file', type=click.Path(exists=True))
@click.pass_context
def cookies(ctx, cookies_file):
    """Load session cookies from a JSON file."""
    agent = ctx.obj['agent']
    
    try:
        with open(cookies_file, 'r') as f:
            cookies = json.load(f)
        
        agent.set_session_cookies(cookies)
        click.echo(f"Loaded {len(cookies)} cookies from {cookies_file}")
    except Exception as e:
        click.echo(f"Error loading cookies: {str(e)}", err=True)
        sys.exit(1)


def main():
    """Main entry point for the CLI."""
    cli()


if __name__ == '__main__':
    # python -m src.main scrape-topic "https://xamvn.blog/threads/97066/" --max-pages 1
    main()