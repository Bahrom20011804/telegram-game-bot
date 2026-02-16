"""Session manager for game sessions with distributed locks."""

import asyncio
import uuid
from typing import Optional, Dict, Any
from redis.asyncio import Redis
import json


class SessionManager:
    """Manage game sessions with Redis-based distributed locks."""

    def __init__(self, redis: Redis):
        """Initialize session manager with Redis connection."""
        self.redis = redis
        self.lock_timeout = 30  # seconds

    async def create_session(
        self,
        chat_id: int,
        game_type: str,
        initial_state: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Create a new game session.
        
        Returns:
            session_id (UUID string)
        """
        session_id = str(uuid.uuid4())
        key = f"session:{session_id}"
        
        session_data = {
            "session_id": session_id,
            "chat_id": chat_id,
            "game_type": game_type,
            "state": initial_state or {},
            "created_at": asyncio.get_event_loop().time()
        }
        
        await self.redis.setex(
            key,
            3600 * 24,  # 24 hours TTL
            json.dumps(session_data)
        )
        
        # Add to chat's active sessions
        await self.redis.sadd(f"chat_sessions:{chat_id}", session_id)
        
        return session_id

    async def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get session data by ID."""
        key = f"session:{session_id}"
        data = await self.redis.get(key)
        
        if data:
            return json.loads(data)
        return None

    async def update_session(self, session_id: str, state: Dict[str, Any]):
        """Update session state."""
        session = await self.get_session(session_id)
        if session:
            session["state"] = state
            key = f"session:{session_id}"
            await self.redis.setex(
                key,
                3600 * 24,
                json.dumps(session)
            )

    async def delete_session(self, session_id: str):
        """Delete a session."""
        session = await self.get_session(session_id)
        if session:
            chat_id = session["chat_id"]
            await self.redis.delete(f"session:{session_id}")
            await self.redis.srem(f"chat_sessions:{chat_id}", session_id)

    async def get_chat_session(self, chat_id: int, game_type: Optional[str] = None) -> Optional[str]:
        """Get active session ID for a chat."""
        session_ids = await self.redis.smembers(f"chat_sessions:{chat_id}")
        
        for sid_bytes in session_ids:
            sid = sid_bytes.decode() if isinstance(sid_bytes, bytes) else sid_bytes
            session = await self.get_session(sid)
            if session:
                if game_type is None or session["game_type"] == game_type:
                    return sid
        
        return None

    async def acquire_lock(self, resource: str, timeout: int = 30) -> Optional[str]:
        """
        Acquire a distributed lock.
        
        Args:
            resource: Resource to lock (e.g., "chat:123")
            timeout: Lock timeout in seconds
        
        Returns:
            Lock token if acquired, None otherwise
        """
        lock_key = f"lock:{resource}"
        lock_token = str(uuid.uuid4())
        
        acquired = await self.redis.set(
            lock_key,
            lock_token,
            nx=True,
            ex=timeout
        )
        
        return lock_token if acquired else None

    async def release_lock(self, resource: str, token: str) -> bool:
        """
        Release a distributed lock.
        
        Args:
            resource: Resource to unlock
            token: Lock token from acquire_lock
        
        Returns:
            True if released, False if lock was already released or token mismatch
        """
        lock_key = f"lock:{resource}"
        
        # Lua script to atomically check and delete
        lua_script = """
        if redis.call("get", KEYS[1]) == ARGV[1] then
            return redis.call("del", KEYS[1])
        else
            return 0
        end
        """
        
        result = await self.redis.eval(lua_script, 1, lock_key, token)
        return bool(result)
