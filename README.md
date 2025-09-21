# Forum Scraper Agent

An AI-powered forum data collection tool that specializes in scraping forum topics from various forum platforms including vBulletin, phpBB, SMF, MyBB, XenForo, Vanilla, and Discourse.

## Features

- **Multi-Platform Support**: Automatically detects and adapts to different forum platforms
- **Intelligent Pagination**: Handles various pagination patterns automatically
- **Structured Data Output**: Generates clean JSON files with consistent data structure
- **Respectful Scraping**: Includes rate limiting and proper request handling
- **Extensible Architecture**: Easy to add support for new forum platforms
- **Command-Line Interface**: Easy-to-use CLI for scraping operations
- **Configuration Management**: Flexible configuration system with YAML files

## Installation

1. Clone the repository:
```bash
git clone https://github.com/your-username/forum-scraper-agent.git
cd forum-scraper-agent
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

## Quick Start

### Basic Usage

Scrape a single forum topic:
```bash
python -m src.main scrape-topic https://example.com/forum/topic/12345
```

Scrape multiple forum topics:
```bash
python -m src.main scrape-topics https://example.com/forum/topic/12345 https://example.com/forum/topic/67890
```

Detect the platform of a forum:
```bash
python -m src.main detect https://example.com/forum/topic/12345
```

### Advanced Usage

Using a configuration file:
```bash
python -m src.main scrape-topic https://example.com/forum/topic/12345 --config config/settings.yaml
```

Limiting the number of pages to scrape:
```bash
python -m src.main scrape-topic https://example.com/forum/topic/12345 --max-pages 5
```

Specifying output file:
```bash
python -m src.main scrape-topic https://example.com/forum/topic/12345 --output my_topic.json
```

## Configuration

The agent can be configured using YAML configuration files. See `config/settings.yaml` for a complete configuration example.

### Configuration Options

#### Scraper Settings
- `user_agent`: User agent string for HTTP requests
- `request_delay`: Delay between requests in seconds
- `max_retries`: Maximum number of retry attempts for failed requests
- `timeout`: Request timeout in seconds
- `max_pages`: Maximum number of pages to scrape per topic
- `max_posts_per_page`: Maximum number of posts to extract per page

#### Output Settings
- `directory`: Output directory for scraped data
- `json_indent`: JSON indentation level
- `separate_files`: Whether to save each topic in a separate file
- `include_metadata`: Whether to include metadata in output
- `pretty_print`: Whether to pretty-print JSON output

#### Platform-Specific Settings
Each supported platform has its own configuration section with custom CSS selectors and options.

### Environment Variables

You can also configure the agent using environment variables:

- `SCRAPER_USER_AGENT`: Custom user agent string
- `SCRAPER_REQUEST_DELAY`: Delay between requests
- `SCRAPER_MAX_RETRIES`: Maximum retry attempts
- `SCRAPER_TIMEOUT`: Request timeout
- `SCRAPER_MAX_PAGES`: Maximum pages to scrape
- `OUTPUT_DIRECTORY`: Output directory
- `LOGGING_LEVEL`: Logging level

## Supported Platforms

The agent currently supports the following forum platforms:

- **vBulletin**: Popular commercial forum software
- **phpBB**: Free and open-source forum software
- **SMF** (Simple Machines Forum): Free and open-source forum software
- **MyBB**: Free and open-source forum software
- **XenForo**: Commercial forum software
- **Vanilla**: Cloud-based forum software
- **Discourse**: Modern, open-source forum software
- **Generic**: Fallback for unknown platforms

## Output Format

The agent outputs structured JSON data with the following format:

### Topic Structure
```json
{
  "topic_id": "12345",
  "title": "Discussion Topic Title",
  "url": "https://example.com/forum/topic/12345",
  "author": "username",
  "author_id": "67890",
  "created_at": "2023-09-21T14:52:00",
  "last_updated": "2023-09-21T15:30:00",
  "view_count": 1500,
  "reply_count": 45,
  "forum_name": "General Discussion",
  "forum_category": "Main Category",
  "tags": ["tag1", "tag2"],
  "is_sticky": false,
  "is_locked": false,
  "posts": [...],
  "post_count": 46,
  "metadata": {
    "generated_at": "2023-09-21T16:00:00",
    "generator": "Forum Scraper Agent",
    "version": "1.0.0",
    "format": "json"
  }
}
```

### Post Structure
```json
{
  "post_id": "post_123",
  "author": "username",
  "author_id": "user_456",
  "content": "Post content here...",
  "timestamp": "2023-09-21T14:52:00",
  "post_number": 1,
  "reply_count": 5,
  "is_first_post": true,
  "attachments": null,
  "metadata": null
}
```

## API Usage

You can also use the agent programmatically:

```python
from src.main import ForumScraperAgent

# Initialize the agent
agent = ForumScraperAgent('config/settings.yaml')

# Scrape a single topic
result = agent.scrape_topic('https://example.com/forum/topic/12345')
print(f"Topic saved to: {result}")

# Scrape multiple topics
results = agent.scrape_topics([
    'https://example.com/forum/topic/12345',
    'https://example.com/forum/topic/67890'
])
print(f"Scraped {len(results)} topics")

# Detect platform
platform = agent.detect_platform('https://example.com/forum/topic/12345')
print(f"Detected platform: {platform}")

# Close the agent
agent.close()
```

## Authentication

For private forums that require authentication, you can use cookies:

```bash
python -m src.main cookies cookies.json
```

Where `cookies.json` contains your session cookies in JSON format:

```json
{
  "session_id": "your_session_id",
  "user_token": "your_user_token"
}
```

## Rate Limiting

The agent includes built-in rate limiting to be respectful to forum servers:

- Configurable delay between requests
- Requests per minute limit
- Burst limit for concurrent requests
- Random delays to avoid detection

## Error Handling

The agent includes comprehensive error handling:

- Automatic retry for failed requests
- Exponential backoff for retries
- Graceful handling of missing data
- Error logging and reporting
- Continuation on non-critical errors

## Development

### Project Structure
```
forum-scraper-agent/
├── src/
│   ├── __init__.py
│   ├── main.py                 # Main agent interface
│   ├── core/
│   │   ├── __init__.py
│   │   ├── scraper_engine.py   # Core scraping engine
│   │   └── platform_detector.py # Forum platform detection
│   ├── extractors/
│   │   ├── __init__.py
│   │   ├── base_extractor.py   # Base extractor class
│   │   ├── vbulletin_extractor.py
│   │   ├── phpbb_extractor.py
│   │   ├── smf_extractor.py
│   │   ├── mybb_extractor.py
│   │   ├── xenforo_extractor.py
│   │   ├── vanilla_extractor.py
│   │   ├── discourse_extractor.py
│   │   └── generic_extractor.py
│   ├── handlers/
│   │   ├── __init__.py
│   │   ├── pagination_handler.py
│   │   └── rate_limiter.py
│   ├── models/
│   │   ├── __init__.py
│   │   ├── forum_post.py       # Data models
│   │   └── forum_topic.py
│   ├── output/
│   │   ├── __init__.py
│   │   └── json_formatter.py   # JSON output formatting
│   └── utils/
│       ├── __init__.py
│       └── helpers.py          # Utility functions
├── config/
│   ├── settings.yaml           # Configuration file
│   └── forum_selectors.yaml    # Platform-specific selectors
├── requirements.txt
├── README.md
└── examples/
    └── usage_examples.py
```

### Adding New Platform Support

To add support for a new forum platform:

1. Create a new extractor class inheriting from `BaseExtractor`
2. Implement the required abstract methods:
   - `extract_topic_info()`
   - `extract_posts()`
   - `get_pagination_info()`
   - `get_next_page_url()`
3. Add platform detection patterns to `ForumPlatformDetector`
4. Add platform configuration to `settings.yaml`
5. Update the scraper engine to use the new extractor

### Running Tests

```bash
pytest tests/
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Run the test suite
6. Submit a pull request

## License

This project is licensed under the MIT License. See the LICENSE file for details.

## Disclaimer

This tool is for educational and research purposes. Please respect the terms of service of the websites you scrape and use the tool responsibly. The authors are not responsible for any misuse of this tool.

## Support

If you encounter any issues or have questions:

1. Check the documentation
2. Search existing issues
3. Create a new issue with detailed information
4. Join our community discussions

## Changelog

### v1.0.0
- Initial release
- Support for vBulletin, phpBB, SMF, MyBB, XenForo, Vanilla, and Discourse
- Command-line interface
- Configuration management
- JSON output formatting
- Rate limiting and error handling