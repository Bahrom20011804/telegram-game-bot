"""Patrol filters for spam, flood, and links."""

import re
import time
from typing import Dict, List, Optional
from aiogram.types import Message
from app.db.repositories.patrol_repo import PatrolRepository


class PatrolFilters:
    """Patrol filters for message checking."""
    
    # Regex patterns
    URL_PATTERN = re.compile(r'https?://\S+|www\.\S+', re.IGNORECASE)
    
    def __init__(self):
        """Initialize patrol filters."""
        # In-memory flood tracking (could be moved to Redis)
        self.flood_tracker: Dict[int, List[float]] = {}
    
    def check_flood(self, user_id: int, chat_id: int, limit: int = 5, window: int = 10) -> bool:
        """
        Check if user is flooding.
        
        Returns True if flooding detected.
        """
        now = time.time()
        key = f"user:{user_id}:chat:{chat_id}"
        
        # Get user's message times
        if key not in self.flood_tracker:
            self.flood_tracker[key] = []
        
        messages = self.flood_tracker[key]
        
        # Remove old messages outside window
        messages = [t for t in messages if now - t < window]
        
        # Add current message
        messages.append(now)
        self.flood_tracker[key] = messages
        
        # Check if exceeded limit
        return len(messages) > limit
    
    def check_links(self, message: Message, whitelist: List[str] = None) -> bool:
        """
        Check if message contains links.
        
        Returns True if links detected and not whitelisted.
        """
        if not message.text and not message.caption:
            return False
        
        text = message.text or message.caption or ""
        
        # Check for URLs
        urls = self.URL_PATTERN.findall(text)
        
        if not urls:
            return False
        
        # Check whitelist
        if whitelist:
            for url in urls:
                if not any(domain in url for domain in whitelist):
                    return True
            return False
        
        return True
    
    def check_caps(self, message: Message, threshold: float = 0.7, min_length: int = 10) -> bool:
        """
        Check if message has excessive caps.
        
        Returns True if caps ratio exceeds threshold.
        """
        text = message.text or message.caption or ""
        
        if len(text) < min_length:
            return False
        
        # Count letters
        letters = [c for c in text if c.isalpha()]
        if not letters:
            return False
        
        # Calculate caps ratio
        caps_count = sum(1 for c in letters if c.isupper())
        ratio = caps_count / len(letters)
        
        return ratio > threshold
    
    def check_keywords(self, message: Message, keywords: List[str]) -> bool:
        """
        Check if message contains banned keywords.
        
        Returns True if banned keyword found.
        """
        text = (message.text or message.caption or "").lower()
        
        return any(keyword.lower() in text for keyword in keywords)
    
    def check_forward(self, message: Message) -> bool:
        """
        Check if message is forwarded from a channel.
        
        Returns True if forwarded from channel.
        """
        return message.forward_from_chat is not None and message.forward_from_chat.type == "channel"


# Global filter instance
patrol_filters = PatrolFilters()
