from typing import Dict, Optional
from domain.services.distributed_session_service import DistributedSessionService
from domain.services.distributed_cursor_service import DistributedCursorService
from domain.models.operation import OperationHistory
from domain.events.session_events import CodeChanged
from infrastructure.storage.distributed_redis_storage import DistributedRedisStorage
from application.interfaces.messaging import MessageBroadcaster
from application.interfaces.event_bus import EventBus
from domain.ot_types import TextOperation
import logging

logger = logging.getLogger(__name__)

class DistributedCodeChangeHandler: 
    """Code change handler for distributed multi-instance deployment"""
    
    def __init__(self, session_service: DistributedSessionService, 
                 cursor_service: DistributedCursorService,
                 storage: DistributedRedisStorage, 
                 broadcaster: MessageBroadcaster, 
                 event_bus: EventBus):
        self.session_service = session_service
        self.cursor_service = cursor_service
        self.storage = storage
        self.broadcaster = broadcaster
        self.event_bus = event_bus
    
    async def handle_code_change(self, session_id: str, user_id: str, data: Dict) -> None:
        """Handle code change with distributed locking"""
        # Get session
        session = await self.session_service.get_session(session_id)
        if not session:
            await self.broadcaster.send_to_user(session_id, user_id, {
                "type": "error",
                "message": "Session not found"
            })
            return
        
        change = data.get("change", {})
        client_version = data.get("version", 0)
        
        # Use distributed lock
        session_lock = self.session_service.get_session_lock(session_id)
        
        async with session_lock:
            try:
                # Re-fetch session inside lock to ensure latest state
                session = await self.session_service.get_session(session_id)
                if not session:
                    await self._send_error(session_id, user_id, "Session not found")
                    return
                
                # Get operation from client
                operation_data = change.get("operation")
                if not operation_data:
                    await self._send_error(session_id, user_id, "No operation data")
                    return
                
                client_op = TextOperation.from_dict(operation_data)
                
                # Handle version mismatch
                if client_version < session.version:
                    # Transform against missed operations
                    client_op = await self._transform_against_missed_ops(
                        session_id, client_op, client_version, session.version
                    )
                    if not client_op:
                        await self._send_resync(session_id, user_id, session)
                        return
                elif client_version > session.version:
                    # Client is ahead - they need to resync
                    await self._send_resync(session_id, user_id, session,
                        f"Client version ahead: {client_version} > {session.version}")
                    return
                
                # Validate operation
                if client_op.base_length != len(session.code):
                    await self._send_resync(session_id, user_id, session, 
                        f"Base length mismatch: {client_op.base_length} != {len(session.code)}")
                    return
                
                # Apply operation
                try:
                    new_code = client_op.apply(session.code)
                except Exception as e:
                    await self._send_resync(session_id, user_id, session,
                        f"Failed to apply operation: {str(e)}")
                    return
                
                # Update session
                session.code = new_code
                session.version += 1
                
                # Save to history FIRST (important for consistency)
                op_history = OperationHistory(
                    operation=client_op.to_dict(),
                    version=session.version,
                    user_id=user_id
                )
                await self.storage.save_operation_history(session_id, [op_history])
                
                # Transform cursors
                transformed_cursors = await self.cursor_service.transform_cursors(
                    session_id, client_op, user_id, new_code
                )
                
                # Save session (this might trigger snapshot)
                await self.storage.save_session(session)
                
                # Send acknowledgment to the user who made the change
                await self.broadcaster.send_to_user(session_id, user_id, {
                    "type": "operation_ack",
                    "version": session.version,
                    "your_cursor": transformed_cursors.get(user_id)
                })
                
                # Broadcast to all other users (Redis Pub/Sub handles distribution)
                await self.broadcaster.broadcast_to_session(session_id, {
                    "type": "remote_operation",
                    "operation": client_op.to_dict(),
                    "version": session.version,
                    "user_id": user_id,
                    "transformed_cursors": transformed_cursors
                }, exclude_user_id=user_id)
                
                # Publish event
                await self.event_bus.publish(CodeChanged(
                    session_id=session_id,
                    user_id=user_id,
                    operation=client_op.to_dict(),
                    version=session.version
                ))
                
                logger.debug(f"Applied operation from {user_id} to session {session_id}, "
                           f"new version: {session.version}")
                
            except Exception as e:
                logger.error(f"Error handling code change: {e}", exc_info=True)
                await self._send_error(session_id, user_id, str(e))
    
    async def _transform_against_missed_ops(self, session_id: str, client_op: TextOperation,
                                          client_version: int, server_version: int) -> Optional[TextOperation]:
        """Transform client operation against missed server operations"""
        if client_version >= server_version:
            return client_op
        
        # Get operations the client missed
        missed_ops = await self.storage.get_operations_since(session_id, client_version)
        
        if not missed_ops:
            # No operations to transform against
            return client_op
        
        transformed_op = client_op
        for op_history in missed_ops:
            missed_op = TextOperation.from_dict(op_history.operation)
            try:
                # Transform client op against each missed operation
                transformed_op, _ = TextOperation.transform(transformed_op, missed_op)
            except Exception as e:
                logger.error(f"Transform failed: {e}")
                return None
        
        logger.debug(f"Transformed operation against {len(missed_ops)} missed operations")
        return transformed_op
    
    async def _send_error(self, session_id: str, user_id: str, message: str) -> None:
        """Send error message to user"""
        await self.broadcaster.send_to_user(session_id, user_id, {
            "type": "error",
            "message": message
        })
    
    async def _send_resync(self, session_id: str, user_id: str, session, reason: str = "") -> None:
        """Send resync message to user with current state"""
        # Get all current cursors
        cursors = await self.cursor_service.get_all_cursors(session_id)
        cursors_dict = {uid: cursor.to_dict() for uid, cursor in cursors.items()}
        
        await self.broadcaster.send_to_user(session_id, user_id, {
            "type": "resync",
            "code": session.code,
            "version": session.version,
            "cursors": cursors_dict,
            "reason": reason
        })
        
        logger.info(f"Sent resync to user {user_id} in session {session_id}: {reason}")
