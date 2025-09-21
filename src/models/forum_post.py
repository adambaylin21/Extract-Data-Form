"""
Data model for forum posts.

This module defines the structure and validation for forum post data.
"""

from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field, validator


class ForumPost(BaseModel):
    """
    Represents a single forum post with all relevant information.
    """
    
    post_id: str = Field(..., description="Unique identifier for the post")
    author: str = Field(..., description="Username of the post author")
    author_id: Optional[str] = Field(None, description="Unique identifier for the author")
    content: str = Field(..., description="Main content of the post")
    timestamp: datetime = Field(..., description="Timestamp when the post was created")
    post_number: int = Field(..., description="Position of the post in the thread")
    reply_count: Optional[int] = Field(0, description="Number of replies to this post")
    is_first_post: bool = Field(False, description="Whether this is the first post in the thread")
    attachments: Optional[Dict[str, Any]] = Field(None, description="Information about attachments")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional metadata")
    
    @validator('content')
    def validate_content(cls, v):
        """Validate and clean post content."""
        if not v or not v.strip():
            raise ValueError("Post content cannot be empty")
        return v.strip()
    
    @validator('author')
    def validate_author(cls, v):
        """Validate author name."""
        if not v or not v.strip():
            raise ValueError("Author name cannot be empty")
        return v.strip()
    
    class Config:
        """Configuration for the ForumPost model."""
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
        schema_extra = {
            "example": {
                "post_id": "12345",
                "author": "john_doe",
                "author_id": "67890",
                "content": "This is the content of the forum post.",
                "timestamp": "2023-09-21T14:52:00",
                "post_number": 1,
                "reply_count": 5,
                "is_first_post": True,
                "attachments": None,
                "metadata": {
                    "views": 150,
                    "likes": 10
                }
            }
        }
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert the ForumPost to a dictionary."""
        return self.dict()
    
    def to_json(self) -> str:
        """Convert the ForumPost to a JSON string."""
        return self.json()