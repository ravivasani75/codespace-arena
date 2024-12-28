import json
from typing import Optional, List, Dict, Set
from datetime import datetime
import redis.asyncio as redis
from application.interfaces.storage import SessionStorage
from domain.models.session import Session
from domain.models.operation import OperationHistory
from domain.models.user import User
from domain.models.cursor import Cursor, CursorPosition
import logging

logger = logging.getLogger(__name__)

class DistributedRedisStorage(SessionStorage):
    """Enhanced Redis storage with distributed state management and snapshots"""
    
    def __init__(self, redis_client: redis.Redis, snapshot_interval: int = 100):
        self.redis = redis_client
        self.snapshot_interval = snapshot_interval  # Operations between snapshots
    
    # Helper method to handle bytes/string conversion
    def _decode_value(self, value):
        """Decode bytes to string if needed"""
        if isinstance(value, bytes):
            return value.decode('utf-8')
        return value
    
    # Session Management
    async def save_session(self, session: Session) -> None:
        """Save session with atomic version update"""
        session_key = f"session:{session.id}"
        
        # Use pipeline for atomic updates
        async with self.redis.pipeline() as pipe:
            pipe.set(session_key, json.dumps(session.to_dict()))
            pipe.expire(session_key, 86400 * 7)  # 7 days
            
            # Update session index
            pipe.sadd("sessions:active", session.id)
            
            await pipe.execute()
        
        # Check if we need to create a snapshot
        await self._check_snapshot_needed(session)
    
    async def get_session(self, session_id: str) -> Optional[Session]:
        """Get session from Redis"""
        data = await self.redis.get(f"session:{session_id}")
        if data:
            # Handle bytes
            if isinstance(data, bytes):
                data = data.decode('utf-8')
            return Session.from_dict(json.loads(data))
        return None
    
    async def delete_session(self, session_id: str) -> None:
        """Delete session and all related data"""
        # Keys to delete
        keys = [
            f"session:{session_id}",
            f"session:{session_id}:ops",
            f"session:{session_id}:users",
            f"session:{session_id}:cursors",
            f"session:{session_id}:snapshots",
            f"connections:{session_id}"
        ]
        
        # Remove from indices
        await self.redis.srem("sessions:active", session_id)
        
        # Delete all keys
        if keys:
            await self.redis.delete(*keys)
    
    # Operation History with Snapshots
    async def save_operation_history(self, session_id: str, 
                                   operations: List[OperationHistory]) -> None:
        """Save operations and trigger snapshot if needed"""
        ops_key = f"session:{session_id}:ops"
        
        async with self.redis.pipeline() as pipe:
            for op in operations:
                pipe.rpush(ops_key, json.dumps(op.to_dict()))
            
            # Set expiry
            pipe.expire(ops_key, 86400 * 7)  # 7 days
            
            await pipe.execute()
        
        # Get operation count
        ops_count = await self.redis.llen(ops_key)
        
        # Check if we need to compact
        if ops_count > self.snapshot_interval * 2:
            session = await self.get_session(session_id)
            if session:
                await self._create_snapshot(session_id, session)
    
    async def get_operations_since(self, session_id: str, version: int) -> List[OperationHistory]:
        """Get operations since version, considering snapshots"""
        # Check for snapshots first
        snapshot = await self._get_latest_snapshot(session_id)
        
        if snapshot and snapshot['version'] > version:
            # Client is too far behind, they need to resync from snapshot
            return []
        
        # Get operations
        ops_key = f"session:{session_id}:ops"
        ops_data = await self.redis.lrange(ops_key, 0, -1)
        
        operations = []
        for data in ops_data:
            # Decode bytes if needed
            if isinstance(data, bytes):
                data = data.decode('utf-8')
            
            op_dict = json.loads(data)
            if op_dict['version'] > version:
                op_dict['timestamp'] = datetime.fromisoformat(op_dict['timestamp'])
                operations.append(OperationHistory(**op_dict))
        
        return operations
    
    # User Management (Distributed)
    async def add_user_to_session(self, session_id: str, user: User) -> None:
        """Add user to session in Redis"""
        users_key = f"session:{session_id}:users"
        user_data = json.dumps(user.to_dict())
        
        await self.redis.hset(users_key, user.id, user_data)
        await self.redis.expire(users_key, 86400)  # 24 hours
    
    async def remove_user_from_session(self, session_id: str, user_id: str) -> None:
        """Remove user from session in Redis"""
        users_key = f"session:{session_id}:users"
        await self.redis.hdel(users_key, user_id)
    
    async def get_session_users(self, session_id: str) -> List[User]:
        """Get all users in a session"""
        users_key = f"session:{session_id}:users"
        users_data = await self.redis.hgetall(users_key)
        
        users = []
        for user_id, user_data in users_data.items():
            # Decode bytes if needed
            user_data = self._decode_value(user_data)
            user_dict = json.loads(user_data)
            users.append(User(
                id=user_dict['id'],
                name=user_dict['name'],
                color=user_dict['color'],
                session_id=session_id
            ))
        
        return users
    
    # Cursor Management (Distributed)
    async def save_cursor(self, session_id: str, cursor: Cursor) -> None:
        """Save cursor position in Redis"""
        cursors_key = f"session:{session_id}:cursors"
        cursor_data = json.dumps(cursor.to_dict())
        
        await self.redis.hset(cursors_key, cursor.user_id, cursor_data)
        await self.redis.expire(cursors_key, 3600)  # 1 hour
    
    async def get_cursor(self, session_id: str, user_id: str) -> Optional[Cursor]:
        """Get cursor position from Redis"""
        cursors_key = f"session:{session_id}:cursors"
        cursor_data = await self.redis.hget(cursors_key, user_id)
        
        if cursor_data:
            # Decode bytes if needed
            cursor_data = self._decode_value(cursor_data)
            data = json.loads(cursor_data)
            return Cursor(
                user_id=user_id,
                position=CursorPosition(
                    line_number=data['position']['lineNumber'],
                    column=data['position']['column'],
                    offset=data.get('offset', 0)
                )
            )
        return None
    
    async def get_all_cursors(self, session_id: str) -> Dict[str, Cursor]:
        """Get all cursors for a session"""
        cursors_key = f"session:{session_id}:cursors"
        cursors_data = await self.redis.hgetall(cursors_key)
        
        cursors = {}
        for user_id, cursor_data in cursors_data.items():
            # Decode bytes if needed
            user_id = self._decode_value(user_id)
            cursor_data = self._decode_value(cursor_data)
            
            data = json.loads(cursor_data)
            cursors[user_id] = Cursor(
                user_id=data['user_id'],
                position=CursorPosition(
                    line_number=data['position']['lineNumber'],
                    column=data['position']['column'],
                    offset=data.get('offset', 0)
                )
            )
        
        return cursors
    
    async def remove_cursor(self, session_id: str, user_id: str) -> None:
        """Remove cursor from Redis"""
        cursors_key = f"session:{session_id}:cursors"
        await self.redis.hdel(cursors_key, user_id)
    
    # Snapshot Management
    async def _create_snapshot(self, session_id: str, session: Session) -> None:
        """Create a snapshot of current document state"""
        snapshot_key = f"session:{session_id}:snapshots"
        
        snapshot_data = {
            "version": session.version,
            "code": session.code,
            "language": session.language,
            "created_at": datetime.utcnow().isoformat()
        }
        
        # Store snapshot
        await self.redis.hset(
            snapshot_key, 
            str(session.version), 
            json.dumps(snapshot_data)
        )
        
        # Keep only last 5 snapshots
        all_versions = await self.redis.hkeys(snapshot_key)
        if len(all_versions) > 5:
            # Decode version keys
            versions = []
            for v in all_versions:
                v_str = self._decode_value(v)
                try:
                    versions.append(int(v_str))
                except ValueError:
                    continue
            
            versions.sort()
            old_versions = versions[:-5]
            if old_versions:
                await self.redis.hdel(snapshot_key, *[str(v) for v in old_versions])
        
        # Compact operations - remove ops before snapshot
        await self._compact_operations(session_id, session.version)
        
        logger.info(f"Created snapshot for session {session_id} at version {session.version}")
    
    async def _get_latest_snapshot(self, session_id: str) -> Optional[Dict]:
        """Get the latest snapshot for a session"""
        snapshot_key = f"session:{session_id}:snapshots"
        all_snapshots = await self.redis.hgetall(snapshot_key)
        
        if not all_snapshots:
            return None
        
        # Find latest version
        versions = []
        for v in all_snapshots.keys():
            v_str = self._decode_value(v)
            try:
                versions.append(int(v_str))
            except ValueError:
                continue
        
        if not versions:
            return None
        
        latest_version = max(versions)
        
        # Get snapshot data - handle both string and bytes keys
        snapshot_data = None
        
        # Try string key first
        snapshot_data = all_snapshots.get(str(latest_version))
        
        # If not found, try bytes key
        if snapshot_data is None:
            snapshot_data = all_snapshots.get(str(latest_version).encode())
        
        if snapshot_data:
            snapshot_data = self._decode_value(snapshot_data)
            return json.loads(snapshot_data)
        
        return None
    
    async def _compact_operations(self, session_id: str, snapshot_version: int) -> None:
        """Remove operations that are included in snapshot"""
        ops_key = f"session:{session_id}:ops"
        
        # Get all operations
        all_ops = await self.redis.lrange(ops_key, 0, -1)
        
        # Keep only operations after snapshot
        ops_to_keep = []
        for op_data in all_ops:
            # Decode bytes if needed
            op_data_str = self._decode_value(op_data)
            op = json.loads(op_data_str)
            if op['version'] > snapshot_version:
                ops_to_keep.append(op_data_str)
        
        # Replace list with compacted version
        if len(ops_to_keep) < len(all_ops):
            async with self.redis.pipeline() as pipe:
                pipe.delete(ops_key)
                if ops_to_keep:
                    pipe.rpush(ops_key, *ops_to_keep)
                pipe.expire(ops_key, 86400 * 7)
                await pipe.execute()
            
            logger.info(f"Compacted operations for session {session_id}: "
                       f"{len(all_ops)} -> {len(ops_to_keep)}")
    
    async def _check_snapshot_needed(self, session: Session) -> None:
        """Check if snapshot is needed based on version"""
        if session.version > 0 and session.version % self.snapshot_interval == 0:
            await self._create_snapshot(session.id, session)
    
    # Recovery Methods
    async def get_session_with_snapshot(self, session_id: str) -> Optional[Session]:
        """Get session state from snapshot + operations"""
        # Try regular session first
        session = await self.get_session(session_id)
        if session:
            return session
        
        # Try to reconstruct from snapshot
        snapshot = await self._get_latest_snapshot(session_id)
        if not snapshot:
            return None
        
        # Create session from snapshot
        session = Session(
            id=session_id,
            code=snapshot['code'],
            language=snapshot['language'],
            version=snapshot['version']
        )
        
        # Apply operations since snapshot
        ops = await self.get_operations_since(session_id, snapshot['version'])
        for op in ops:
            # This would need the actual OT application logic
            session.version = op.version
        
        return session
    
    # Monitoring Methods
    async def get_active_sessions(self) -> Set[str]: 
        """Get all active session IDs"""
        session_ids = await self.redis.smembers("sessions:active")
        return {self._decode_value(sid) for sid in session_ids}
    
    async def get_session_stats(self, session_id: str) -> Dict:
        """Get statistics for a session"""
        ops_count = await self.redis.llen(f"session:{session_id}:ops")
        users_count = await self.redis.hlen(f"session:{session_id}:users")
        connections_count = await self.redis.scard(f"connections:{session_id}")
        
        return {
            "operations_count": ops_count,
            "users_count": users_count,
            "connections_count": connections_count
        }
