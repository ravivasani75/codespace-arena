from typing import Dict, List, Optional
from domain.services.session_service import SessionService
from domain.services.cursor_service import CursorService
from domain.models.operation import OperationHistory
from domain.events.session_events import CodeChanged
from application.interfaces.storage import SessionStorage
from application.interfaces.messaging import MessageBroadcaster
from application.interfaces.event_bus import EventBus
from domain.ot_types import TextOperation
import logging

logger = logging.getLogger(__name__)

class CodeChangeHandler:
    def __init__(self, session_service: SessionService, cursor_service: CursorService,
                 storage: SessionStorage, broadcaster: MessageBroadcaster, event_bus: EventBus):
        self.session_service = session_service
        self.cursor_service = cursor_service
        self.storage = storage
        self.broadcaster = broadcaster
        self.event_bus = event_bus
        self.operation_history: Dict[str, List[OperationHistory]] = {}
    
    async def handle_code_change(self, session_id: str, user_id: str, data: Dict) -> None:
        session = await self.session_service.get_session(session_id)
        if not session:
            await self.broadcaster.send_to_user(session_id, user_id, {
                "type": "error",
                "message": "Session not found"
            })
            return
        
        change = data.get("change", {})
        client_version = data.get("version", 0)
        
        session_lock = self.session_service.get_session_lock(session_id)
        
        async with session_lock:
            try:
                # Get operation from client
                operation_data = change.get("operation")
                if not operation_data:
                    await self._send_error(session_id, user_id, "No operation data")
                    return
                
                client_op = TextOperation.from_dict(operation_data)
                
                # Handle version mismatch
                if client_version < session.version:
                    client_op = await self._transform_against_missed_ops(
                        session_id, client_op, client_version, session.version
                    )
                    if not client_op:
                        await self._send_resync(session_id, user_id, session)
                        return
                
                # Validate operation
                if client_op.base_length != len(session.code):
                    await self._send_resync(session_id, user_id, session, 
                        f"Base length mismatch: {client_op.base_length} != {len(session.code)}")
                    return
                
                # Apply operation
                new_code = client_op.apply(session.code)
                session.code = new_code
                session.version += 1
                
                # Save to history
                op_history = OperationHistory(
                    operation=client_op.to_dict(),
                    version=session.version,
                    user_id=user_id
                )
                await self._add_to_history(session_id, op_history)
                
                # Transform cursors
                transformed_cursors = self.cursor_service.transform_cursors(
                    session_id, client_op, user_id, new_code
                )
                
                # Save session
                await self.storage.save_session(session)
                
                # Send acknowledgment
                await self.broadcaster.send_to_user(session_id, user_id, {
                    "type": "operation_ack",
                    "version": session.version,
                    "your_cursor": transformed_cursors.get(user_id)
                })
                
                # Broadcast to others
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
                
            except Exception as e:
                logger.error(f"Error handling code change: {e}", exc_info=True)
                await self._send_error(session_id, user_id, str(e))
    
    async def _transform_against_missed_ops(self, session_id: str, client_op: TextOperation,
                                          client_version: int, server_version: int) -> Optional[TextOperation]:
        missed_ops = await self.storage.get_operations_since(session_id, client_version)
        
        transformed_op = client_op
        for op_history in missed_ops:
            missed_op = TextOperation.from_dict(op_history.operation)
            try:
                transformed_op, _ = TextOperation.transform(transformed_op, missed_op)
            except Exception:
                return None
        
        return transformed_op
    
    async def _add_to_history(self, session_id: str, operation: OperationHistory) -> None:
        if session_id not in self.operation_history:
            self.operation_history[session_id] = []
        
        self.operation_history[session_id].append(operation)
        
        # Keep only last 1000 operations in memory
        if len(self.operation_history[session_id]) > 1000:
            self.operation_history[session_id] = self.operation_history[session_id][-1000:]
        
        # Save to storage
        await self.storage.save_operation_history(session_id, [operation])
    
    async def _send_error(self, session_id: str, user_id: str, message: str) -> None:
        await self.broadcaster.send_to_user(session_id, user_id, {
            "type": "error",
            "message": message
        })
    
    async def _send_resync(self, session_id: str, user_id: str, session, reason: str = "") -> None:
        await self.broadcaster.send_to_user(session_id, user_id, {
            "type": "resync",
            "code": session.code,
            "version": session.version,
            "reason": reason
        })
