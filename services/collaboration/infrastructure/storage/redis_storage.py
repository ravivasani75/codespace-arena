import json
from typing import Optional, List
from datetime import datetime
import redis.asyncio as redis
from application.interfaces.storage import SessionStorage
from domain.models.session import Session
from domain.models.operation import OperationHistory

class RedisSessionStorage(SessionStorage):
    def __init__(self, redis_client: redis.Redis):
        self.redis_client = redis_client
    
    async def save_session(self, session: Session) -> None:
        await self.redis_client.set(
            f"session:{session.id}",
            json.dumps(session.to_dict()),
            ex=86400  # 24 hours
        )
    
    async def get_session(self, session_id: str) -> Optional[Session]:
        data = await self.redis_client.get(f"session:{session_id}")
        if data:
            return Session.from_dict(json.loads(data))
        return None
    
    async def delete_session(self, session_id: str) -> None:
        await self.redis_client.delete(f"session:{session_id}")
    
    async def save_operation_history(self, session_id: str, operations: List[OperationHistory]) -> None:
        for op in operations:
            await self.redis_client.rpush(
                f"session:{session_id}:ops",
                json.dumps(op.to_dict())
            )
        # Trim to keep only last 1000 operations
        await self.redis_client.ltrim(f"session:{session_id}:ops", -1000, -1)
    
    async def get_operations_since(self, session_id: str, version: int) -> List[OperationHistory]:
        ops_data = await self.redis_client.lrange(f"session:{session_id}:ops", 0, -1)
        operations = []
        for data in ops_data:
            op_dict = json.loads(data)
            if op_dict['version'] > version:
                # Parse the timestamp
                op_dict['timestamp'] = datetime.fromisoformat(op_dict['timestamp'])
                operations.append(OperationHistory(**op_dict))
        return operations
