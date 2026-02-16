"""Common utility functions."""

from typing import Optional
from datetime import datetime, timedelta


def format_duration(seconds: int) -> str:
    """Format duration in seconds to human-readable string."""
    if seconds < 60:
        return f"{seconds}s"
    elif seconds < 3600:
        minutes = seconds // 60
        return f"{minutes}m"
    else:
        hours = seconds // 3600
        minutes = (seconds % 3600) // 60
        return f"{hours}h {minutes}m"


def get_user_mention(user_id: int, first_name: str, username: Optional[str] = None) -> str:
    """Get user mention string."""
    if username:
        return f"@{username}"
    return f"[{first_name}](tg://user?id={user_id})"


def format_datetime(dt: datetime, format_str: str = "%Y-%m-%d %H:%M") -> str:
    """Format datetime to string."""
    return dt.strftime(format_str)


def is_expired(expires_at: Optional[datetime]) -> bool:
    """Check if datetime has expired."""
    if not expires_at:
        return False
    return datetime.utcnow() > expires_at
