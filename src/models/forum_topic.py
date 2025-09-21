"""
Data model for forum topics.

This module defines the structure and validation for forum topic data.
"""

from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, validator

from .forum_post import ForumPost


class ForumTopic(BaseModel):
    """
    Represents a forum topic/thread containing multiple posts.
    """
    
    topic_id: str = Field(..., description="Unique identifier for the topic")
    title: str = Field(..., description="Title of the topic")
    url: str = Field(..., description="URL of the topic")
    author: str = Field(..., description="Username of the topic creator")
    author_id: Optional[str] = Field(None, description="Unique identifier for the author")
    created_at: datetime = Field(..., description="Timestamp when the topic was created")
    last_updated: Optional[datetime] = Field(None, description="Timestamp when the topic was last updated")
    view_count: Optional[int] = Field(0, description="Number of views for the topic")
    reply_count: Optional[int] = Field(0, description="Number of replies in the topic")
    forum_name: Optional[str] = Field(None, description="Name of the forum where the topic is posted")
    forum_category: Optional[str] = Field(None, description="Category of the forum")
    tags: Optional[List[str]] = Field(None, description="Tags associated with the topic")
    is_sticky: bool = Field(False, description="Whether the topic is pinned/sticky")
    is_locked: bool = Field(False, description="Whether the topic is locked")
    posts: List[ForumPost] = Field(default_factory=list, description="List of posts in the topic")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional metadata")
    
    @validator('title')
    def validate_title(cls, v):
        """Validate topic title."""
        if not v or not v.strip():
            raise ValueError("Topic title cannot be empty")
        return v.strip()
    
    @validator('url')
    def validate_url(cls, v):
        """Validate topic URL."""
        if not v or not v.strip():
            raise ValueError("Topic URL cannot be empty")
        return v.strip()
    
    @validator('author')
    def validate_author(cls, v):
        """Validate author name."""
        if not v or not v.strip():
            raise ValueError("Author name cannot be empty")
        return v.strip()
    
    class Config:
        """Configuration for the ForumTopic model."""
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
        schema_extra = {
            "example": {
                "topic_id": "topic_12345",
                "title": "Discussion about AI and Machine Learning",
                "url": "https://example.com/forum/topic/12345",
                "author": "tech_enthusiast",
                "author_id": "user_67890",
                "created_at": "2023-09-21T14:52:00",
                "last_updated": "2023-09-21T15:30:00",
                "view_count": 1500,
                "reply_count": 45,
                "forum_name": "Technology Discussions",
                "forum_category": "Technology",
                "tags": ["AI", "Machine Learning", "Technology"],
                "is_sticky": False,
                "is_locked": False,
                "posts": [],
                "metadata": {
                    "scraped_at": "2023-09-21T16:00:00",
                    "scraper_version": "1.0.0"
                }
            }
        }
    
    def add_post(self, post: ForumPost) -> None:
        """Add a post to the topic."""
        self.posts.append(post)
    
    def get_post_count(self) -> int:
        """Get the total number of posts in the topic."""
        return len(self.posts)
    
    def get_first_post(self) -> Optional[ForumPost]:
        """Get the first post in the topic."""
        return self.posts[0] if self.posts else None
    
    def get_last_post(self) -> Optional[ForumPost]:
        """Get the last post in the topic."""
        return self.posts[-1] if self.posts else None
    
    def get_posts_by_author(self, author: str) -> List[ForumPost]:
        """Get all posts by a specific author."""
        return [post for post in self.posts if post.author == author]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert the ForumTopic to a dictionary."""
        return self.dict()
    
    def to_json(self) -> str:
        """Convert the ForumTopic to a JSON string."""
        return self.json()