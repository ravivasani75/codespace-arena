import os
import asyncio
import json
import uuid
from datetime import datetime
from typing import Dict, Set, List, Optional
import redis.asyncio as redis
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
import logging

from ot import (
    TextOperation, CursorTransformer, create_operation_from_change,
    position_to_offset, offset_to_position
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="CodeSpace Arena Collaboration Server")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Redis for session storage
redis_client = None
REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379")

class SessionManager:
    def __init__(self):
        self.sessions: Dict[str, Dict] = {}  # session_id -> session data
        self.connections: Dict[str, Set[WebSocket]] = {}  # session_id -> set of websockets
        self.user_cursors: Dict[str, Dict] = {}  # session_id -> {user_id: cursor_data}
        self.pending_operations: Dict[str, List[TextOperation]] = {}  # session_id -> list of operations
        self.session_locks: Dict[str, asyncio.Lock] = {}  
        self.operation_history: Dict[str, List[Dict]] = {}  

    def get_session_lock(self, session_id: str) -> asyncio.Lock:
        """Get or create a lock for a session"""
        if session_id not in self.session_locks:
            self.session_locks[session_id] = asyncio.Lock()
        return self.session_locks[session_id] 

    async def create_session(self, session_id: str = None) -> str:
        """Create a new collaborative session"""
        if not session_id:
            session_id = str(uuid.uuid4())

        self.sessions[session_id] = {
            "id": session_id,
            "created_at": datetime.utcnow().isoformat(),
            "users": [],
            "code": "",
            "language": "python",
            "version": 0,  # For OT versioning
            "operations": []  # History of operations
        }
        self.connections[session_id] = set()
        self.user_cursors[session_id] = {}
        self.pending_operations[session_id] = []

        if redis_client:
            await redis_client.set(
                f"session:{session_id}",
                json.dumps(self.sessions[session_id]),
                ex=86400  # Expire after 24 hours
            )

        return session_id

    async def add_to_history(self, session_id: str, operation: TextOperation, version: int, user_id: str):
        """Add operation to history"""
        if session_id not in self.operation_history:
            self.operation_history[session_id] = []
        
        self.operation_history[session_id].append({
            'operation': operation.to_dict(),
            'version': version,
            'user_id': user_id,
            'timestamp': datetime.utcnow().isoformat()
        })
        
        # Keep only last 1000 operations for memory efficiency
        if len(self.operation_history[session_id]) > 1000:
            self.operation_history[session_id] = self.operation_history[session_id][-1000:]

    async def get_operations_since(self, session_id: str, version: int) -> List[Dict]:
        """Get all operations after a specific version"""
        if session_id not in self.operation_history:
            return []
        
        return [op for op in self.operation_history[session_id] if op['version'] > version]

    async def join_session(self, session_id: str, websocket: WebSocket, user_data: Dict) -> Dict:
        """Join an existing session"""
        if session_id not in self.sessions:
            # Try to load from Redis
            if redis_client:
                session_data = await redis_client.get(f"session:{session_id}")
                if session_data:
                    self.sessions[session_id] = json.loads(session_data)
                    self.connections[session_id] = set()
                    self.user_cursors[session_id] = {}
                    self.pending_operations[session_id] = []
                else:
                    raise ValueError("Session not found")
            else:
                raise ValueError("Session not found")

        # Generate unique user ID if not provided
        user_id = user_data.get("id", str(uuid.uuid4()))
        user_data["id"] = user_id

        # Check if user already exists in session (prevent duplicates)
        existing_users = self.sessions[session_id]["users"]
        existing_user = next((u for u in existing_users if u["id"] == user_id), None)

        if existing_user:
            # Update existing user instead of adding duplicate
            existing_user["name"] = user_data.get("name", existing_user.get("name"))
            user_data = existing_user
        else:
            # New user - assign color and add to session
            user_data["color"] = self._get_user_color(len(existing_users))
            self.sessions[session_id]["users"].append(user_data)

        self.connections[session_id].add(websocket)

        if user_id not in self.user_cursors.get(session_id, {}):
            initial_cursor = {
                "user_id": user_id,
                "position": {"lineNumber": 1, "column": 1},
                "offset": 0
            }
            if session_id not in self.user_cursors:
                self.user_cursors[session_id] = {}
            self.user_cursors[session_id][user_id] = initial_cursor

        return {
            "session": self.sessions[session_id],
            "user": user_data,
            "users": self.sessions[session_id]["users"]
        }

    async def leave_session(self, session_id: str, websocket: WebSocket, user_id: str):
        """Leave a session"""
        if session_id in self.connections:
            self.connections[session_id].discard(websocket)

            if session_id in self.sessions:
                self.sessions[session_id]["users"] = [
                    u for u in self.sessions[session_id]["users"] 
                    if u.get("id") != user_id
                ]

                if session_id in self.user_cursors:
                    self.user_cursors[session_id].pop(user_id, None)

                # Clean up empty sessions
                if not self.connections[session_id]:
                    del self.connections[session_id]
                    await self.cleanup_session(session_id)

    async def cleanup_session(self, session_id: str):
        """Clean up session data when empty"""
        if session_id in self.sessions:
            # Save final state to Redis before cleanup
            if redis_client:
                try:
                    final_state = {
                        'session': self.sessions[session_id],
                        'history': self.operation_history.get(session_id, [])[-100:],
                        'final': True,
                        'saved_at': datetime.utcnow().isoformat()
                    }
                    await redis_client.set(
                        f"session:{session_id}:final",
                        json.dumps(final_state),
                        ex=604800  # Keep for 7 days
                    )
                except Exception as e:
                    logger.error(f"Failed to save final session state: {e}")
            
            # Clean up memory
            del self.sessions[session_id]
            self.operation_history.pop(session_id, None)
            self.user_cursors.pop(session_id, None)
            self.pending_operations.pop(session_id, None)
            self.session_locks.pop(session_id, None)

    async def broadcast_to_session(self, session_id: str, message: Dict, exclude_ws: WebSocket = None):
        """Broadcast message to all users in a session"""
        if session_id in self.connections:
            disconnected = set()
            for ws in self.connections[session_id]:
                if ws != exclude_ws:
                    try:
                        await ws.send_json(message)
                    except:
                        disconnected.add(ws)

            # Clean up disconnected websockets
            for ws in disconnected:
                self.connections[session_id].discard(ws)

    def _get_user_color(self, index: int) -> str:
        """Get a unique color for each user"""
        colors = [
            "#4ECDC4",  # Teal
            "#45B7D1",  # Blue
            "#96CEB4",  # Green
            "#FECA57",  # Yellow
            "#DDA0DD",  # Purple
            "#FF6B6B",  # Red
            "#F7DC6F",  # Gold
            "#98D8C8"   # Mint
        ]
        return colors[index % len(colors)]

session_manager = SessionManager()

@app.on_event("startup")
async def startup():
    """Initialize Redis connection"""
    global redis_client
    try:
        redis_client = await redis.from_url(REDIS_URL)
        await redis_client.ping()
        logger.info("Connected to Redis")
    except Exception as e:
        logger.warning(f"Redis not available: {e}. Using in-memory storage only.")
        redis_client = None

@app.on_event("shutdown")
async def shutdown():
    """Close Redis connection"""
    if redis_client:
        await redis_client.close()

@app.post("/sessions")
async def create_session():
    """Create a new collaboration session"""
    session_id = await session_manager.create_session()
    return {"session_id": session_id}

@app.websocket("/ws/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str):
    """WebSocket endpoint for real-time collaboration"""
    await websocket.accept()
    user_id = None

    try:
        # Wait for user identification
        data = await websocket.receive_json()
        if data.get("type") != "join":
            await websocket.close()
            return

        # Join session
        user_data = data.get("user", {})
        result = await session_manager.join_session(session_id, websocket, user_data)
        user_id = result["user"]["id"]
        
        # Send initial state
        initial_cursors = session_manager.user_cursors.get(session_id, {})

        await websocket.send_json({
            "type": "joined",
            "data": {
                **result,
                "cursors": initial_cursors  # Include current cursor positions
            }
        })

        # Notify others
        await session_manager.broadcast_to_session(
            session_id,
            {
                "type": "user_joined",
                "user": result["user"]
            },
            exclude_ws=websocket
        )

        # Handle messages
        while True:
            data = await websocket.receive_json()
            await handle_message(session_id, user_id, data, websocket)

    except WebSocketDisconnect:
        logger.info(f"User {user_id} disconnected from session {session_id}")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
    finally:
        if user_id:
            await session_manager.leave_session(session_id, websocket, user_id)
            # Notify others about disconnect
            await session_manager.broadcast_to_session(
                session_id,
                {
                    "type": "user_left",
                    "user_id": user_id
                }
            )


async def handle_message(session_id: str, user_id: str, data: Dict, websocket: WebSocket):
    """Handle different types of collaboration messages"""
    msg_type = data.get("type")

    if msg_type == "code_change":
        # Handle code changes with OT
        await handle_code_change_ot(session_id, user_id, data, websocket)

    elif msg_type == "cursor_update":
        # Handle cursor position updates
        cursor_data = data.get("cursor", {})
        cursor_data["user_id"] = user_id

        # Convert line/column to offset for storage
        if session_id in session_manager.sessions:
            code = session_manager.sessions[session_id]["code"]
            if "position" in cursor_data:
                pos = cursor_data["position"]
                try:
                    cursor_data["offset"] = position_to_offset(
                        code, 
                        max(1, pos.get("lineNumber", 1)), 
                        max(1, pos.get("column", 1))
                    )
                except Exception as e:
                    logger.error(f"Failed to convert cursor position: {e}")
                    cursor_data["offset"] = 0

        # Store cursor data
        if session_id not in session_manager.user_cursors:
            session_manager.user_cursors[session_id] = {}
        session_manager.user_cursors[session_id][user_id] = cursor_data

        # Broadcast cursor update
        await session_manager.broadcast_to_session(
            session_id,
            {
                "type": "cursor_update",
                "cursor": cursor_data
            },
            exclude_ws=websocket
        )

    elif msg_type == "selection_update":
        # Handle selection updates
        await session_manager.broadcast_to_session(
            session_id,
            {
                "type": "selection_update",
                "user_id": user_id,
                "selection": data.get("selection", {})
            },
            exclude_ws=websocket
        )

    elif msg_type == "language_change":
        # Handle language change
        if session_id in session_manager.sessions:
            session_manager.sessions[session_id]["language"] = data.get("language")

        await session_manager.broadcast_to_session(
            session_id,
            {
                "type": "language_change",
                "language": data.get("language"),
                "user_id": user_id
            },
            exclude_ws=websocket
        )

async def handle_code_change_ot(session_id: str, user_id: str, data: Dict, websocket: WebSocket):
    """Handle code changes with Operational Transformation"""
    if session_id not in session_manager.sessions:
        return

    session = session_manager.sessions[session_id]
    change = data.get("change", {})
    client_version = data.get("version", 0)
    
    session_lock = session_manager.get_session_lock(session_id)
    
    transformed_cursors = {}
    operation_applied = False
    
    async with session_lock:
        try:
            server_code = session["code"]
            server_version = session["version"]
            
            # Get the operation from the client
            operation_data = change.get("operation")
            if not operation_data:
                logger.error("No operation data received")
                await websocket.send_json({
                    "type": "error",
                    "message": "No operation data"
                })
                return
                
            client_op = TextOperation.from_dict(operation_data)
            
            # If client is behind, transform against missed operations
            if client_version < server_version:
                logger.info(f"Client at version {client_version}, server at {server_version}")
                
                # Get operations the client hasn't seen
                missed_ops = await session_manager.get_operations_since(session_id, client_version)
                
                if missed_ops:
                    # Transform client operation against missed operations
                    transformed_op = client_op
                    for missed in missed_ops:
                        missed_op = TextOperation.from_dict(missed['operation'])
                        try:
                            transformed_op, _ = TextOperation.transform(transformed_op, missed_op)
                        except Exception as e:
                            logger.error(f"Transform failed: {e}")
                            await websocket.send_json({
                                "type": "resync",
                                "code": server_code,
                                "version": server_version
                            })
                            return
                    
                    client_op = transformed_op
            
            # Verify the operation can be applied to current document
            if client_op.base_length != len(server_code):
                logger.error(f"Base length mismatch: op expects {client_op.base_length}, doc is {len(server_code)}")
                logger.error(f"Client version: {client_version}, Server version: {server_version}")
                
                # Send detailed resync with diagnostic info
                await websocket.send_json({
                    "type": "resync",
                    "code": server_code,
                    "version": server_version,
                    "reason": f"Base length mismatch: {client_op.base_length} != {len(server_code)}",
                    "diagnostic": {
                        "client_version": client_version,
                        "server_version": server_version,
                        "doc_length": len(server_code),
                        "op_base_length": client_op.base_length
                    }
                })
                return
            
            # Apply operation
            try:
                new_code = client_op.apply(server_code)
            except Exception as e:
                logger.error(f"Failed to apply operation: {e}")
                await websocket.send_json({
                    "type": "resync",
                    "code": server_code,
                    "version": server_version,
                    "reason": f"Failed to apply operation: {str(e)}"
                })
                return
                
            session["code"] = new_code
            session["version"] += 1
            operation_applied = True
            
            # Add to history
            await session_manager.add_to_history(session_id, client_op, session["version"], user_id)
            
            # Transform all users' cursors
            if session_id in session_manager.user_cursors:
                for uid, cursor_data in session_manager.user_cursors[session_id].items():
                    if "offset" in cursor_data:
                        try:
                            transformed = CursorTransformer.transform_cursor(
                                {"offset": cursor_data["offset"]},
                                client_op,
                                is_own_operation=(uid == user_id)
                            )
                            
                            new_offset = max(0, min(transformed["offset"], len(new_code)))
                            position = offset_to_position(new_code, new_offset)
                            
                            new_cursor_data = {
                                "user_id": uid,
                                "offset": new_offset,
                                "position": position
                            }
                            transformed_cursors[uid] = new_cursor_data
                            session_manager.user_cursors[session_id][uid] = new_cursor_data
                            
                        except Exception as e:
                            logger.error(f"Failed to transform cursor for user {uid}: {e}")
            
        except Exception as e:
            logger.error(f"Unexpected error in handle_code_change_ot: {e}", exc_info=True)
            await websocket.send_json({
                "type": "error",
                "message": str(e),
                "code": session["code"],
                "version": session["version"]
            })
            return
    
    # Only proceed if operation was successfully applied
    if not operation_applied:
        return
        
    await websocket.send_json({
        "type": "operation_ack",
        "version": session["version"],
        "your_cursor": transformed_cursors.get(user_id),
        "transform_required": False
    })
    
    # Broadcast to others
    await session_manager.broadcast_to_session(
        session_id,
        {
            "type": "remote_operation",
            "operation": client_op.to_dict(),
            "version": session["version"],
            "user_id": user_id,
            "transformed_cursors": transformed_cursors
        },
        exclude_ws=websocket
    )

    # Save to Redis
    if redis_client:
        try:
            await redis_client.set(
                f"session:{session_id}",
                json.dumps(session),
                ex=86400
            )
            recent_history = session_manager.operation_history.get(session_id, [])[-50:]
            await redis_client.set(
                f"session:{session_id}:history",
                json.dumps(recent_history),
                ex=86400
            )
        except Exception as e:
            logger.error(f"Failed to save to Redis: {e}")

@app.get("/health")
async def health():
    """Health check"""
    return {"status": "healthy", "sessions": len(session_manager.sessions)}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
