from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import redis.asyncio as redis
from typing import Optional, AsyncGenerator, Dict
import uuid
import os

from config import Config
from infrastructure.storage.distributed_redis_storage import DistributedRedisStorage
from infrastructure.messaging.redis_pubsub_messaging import RedisPubSubBroadcaster
from infrastructure.web.websocket_handler import DistributedWebSocketHandler
from infrastructure.event_bus import SimpleEventBus
from infrastructure.distributed_lock import LockManager
from domain.services.distributed_session_service import DistributedSessionService
from domain.services.distributed_cursor_service import DistributedCursorService
from application.handlers.distributed_code_handler import DistributedCodeChangeHandler
from application.handlers.cursor_handler import AsyncCursorHandler
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DistributedApplication:
    """Distributed application supporting horizontal scaling"""
    
    def __init__(self, config: Optional[Config] = None):
        self.config = config or Config()
        self.redis_client: Optional[redis.Redis] = None
        self.storage: Optional[DistributedRedisStorage] = None
        self.event_bus: Optional[SimpleEventBus] = None
        self.session_service: Optional[DistributedSessionService] = None
        self.cursor_service: Optional[DistributedCursorService] = None
        self.code_handler: Optional[DistributedCodeChangeHandler] = None
        self.cursor_handler: Optional[AsyncCursorHandler] = None
        self.websocket_handler: Optional[DistributedWebSocketHandler] = None
        self.broadcaster: Optional[RedisPubSubBroadcaster] = None
        self.lock_manager: Optional[LockManager] = None
        
        # Create FastAPI app with lifespan
        self.app = FastAPI(
            title=f"CodeSpace Arena - Instance {self.config.instance_id}",
            lifespan=self._lifespan
        )
        self._setup_middleware()
        self._setup_routes()
    
    @asynccontextmanager
    async def _lifespan(self, app: FastAPI) -> AsyncGenerator:
        """Lifespan context manager for proper startup/shutdown"""
        # Startup
        try:
            await self._initialize_services()
            logger.info(f"Instance {self.config.instance_id} started successfully")
            yield
        finally:
            # Shutdown
            await self._cleanup()
            logger.info(f"Instance {self.config.instance_id} shut down")
    
    async def _initialize_services(self):
        """Initialize all services with distributed components"""
        
        # Initialize Redis connection
        try:
            self.redis_client = await redis.from_url(
                self.config.redis_url,
                encoding="utf-8",
                decode_responses=True
            )
            await self.redis_client.ping()
            logger.info("Connected to Redis")
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            raise
        
        # Lock manager
        self.lock_manager = LockManager(self.redis_client)
        
        # Storage with snapshots
        self.storage = DistributedRedisStorage(
            self.redis_client,
            snapshot_interval=self.config.snapshot_interval
        )
        
        # Redis Pub/Sub broadcaster
        self.broadcaster = RedisPubSubBroadcaster(
            self.redis_client,
            self.config.instance_id
        )
        await self.broadcaster.start()
        logger.info("Started Redis Pub/Sub broadcaster")
        
        # Event bus
        self.event_bus = SimpleEventBus()
        
        # Domain services (distributed versions)
        self.session_service = DistributedSessionService(
            self.event_bus, 
            self.storage,
            self.lock_manager
        )
        self.cursor_service = DistributedCursorService(self.storage)
        
        # Application handlers
        self.code_handler = DistributedCodeChangeHandler(
            self.session_service,
            self.cursor_service,
            self.storage,
            self.broadcaster,
            self.event_bus
        )
        
        # Create async-compatible cursor handler
        self.cursor_handler = AsyncCursorHandler(
            self.cursor_service,
            self.broadcaster,
            self.event_bus
        )
        
        # WebSocket handler with distributed components
        self.websocket_handler = DistributedWebSocketHandler(
            self.session_service,
            self.code_handler,
            self.cursor_handler,
            self.broadcaster,
            self.cursor_service
        )
        
        # Recover any existing sessions on startup
        await self._recover_sessions()
    
    async def _recover_sessions(self):
        """Recover active sessions from Redis on startup"""
        try:
            active_sessions = await self.storage.get_active_sessions()
            logger.info(f"Found {len(active_sessions)} active sessions to recover")
            
            for session_id in active_sessions:
                session = await self.storage.get_session_with_snapshot(session_id)
                if session:
                    logger.info(f"Recovered session {session_id} at version {session.version}")
        except Exception as e:
            logger.error(f"Error recovering sessions: {e}")
    
    async def _cleanup(self):
        """Cleanup resources on shutdown"""
        if self.broadcaster:
            await self.broadcaster.stop()
        if self.lock_manager:
            await self.lock_manager.cleanup()
        if self.redis_client:
            await self.redis_client.close()
    
    def _setup_middleware(self):
        """Setup CORS and other middleware"""
        self.app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )
    
    def _setup_routes(self):
        """Setup all application routes"""
        
        @self.app.post("/sessions")
        async def create_session():
            """Create a new collaborative session"""
            session = await self.session_service.create_session()
            return {
                "session_id": session.id,
                "instance_id": self.config.instance_id
            }
        
        @self.app.websocket("/ws/{session_id}")
        async def websocket_endpoint(websocket: WebSocket, session_id: str):
            """WebSocket endpoint for collaboration"""
            # Check if session exists or create it
            session = await self.storage.get_session(session_id)
            if not session:
                session = await self.session_service.create_session(session_id)
                logger.info(f"Created new session {session_id}")
            
            await self.websocket_handler.handle_connection(websocket, session_id)
        
        @self.app.get("/health")
        async def health():
            """Basic health check"""
            return {
                "status": "healthy",
                "instance_id": self.config.instance_id
            }
        
        @self.app.get("/health/detailed")
        async def health_detailed():
            """Detailed health check with metrics"""
            try:
                # Test Redis connection
                await self.redis_client.ping()
                redis_ok = True
            except:
                redis_ok = False
            
            active_sessions = await self.storage.get_active_sessions()
            
            stats = {
                "status": "healthy" if redis_ok else "degraded",
                "instance_id": self.config.instance_id,
                "redis_connected": redis_ok,
                "active_sessions": len(active_sessions),
                "session_details": {}
            }
            
            # Add session statistics
            for session_id in list(active_sessions)[:10]:  # Limit to 10 for performance
                try:
                    stats["session_details"][session_id] = await self.storage.get_session_stats(session_id)
                except:
                    pass
            
            return stats
        
        @self.app.get("/sessions/{session_id}/info")
        async def get_session_info(session_id: str):
            """Get information about a specific session"""
            session = await self.storage.get_session(session_id)
            if not session:
                return {"error": "Session not found"}
            
            users = await self.storage.get_session_users(session_id)
            stats = await self.storage.get_session_stats(session_id)
            
            return {
                "session": session.to_dict(),
                "users": [u.to_dict() for u in users],
                "stats": stats,
                "instance_handling": self.config.instance_id
            }
    
    def get_app(self) -> FastAPI:
        """Get the FastAPI application instance"""
        return self.app

# Create application instance
application = DistributedApplication()
app = application.get_app()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app, 
        host=application.config.host, 
        port=application.config.port,
        log_level="info"
    )
