from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import redis.asyncio as redis
from typing import Optional, AsyncGenerator

from config import Config
from infrastructure.storage.redis_storage import RedisSessionStorage
from infrastructure.storage.memory_storage import InMemorySessionStorage
from infrastructure.messaging.websocket_messaging import WebSocketBroadcaster
from infrastructure.web.websocket_handler import WebSocketHandler
from infrastructure.event_bus import SimpleEventBus
from domain.services.session_service import SessionService
from domain.services.cursor_service import CursorService
from application.handlers.code_handler import CodeChangeHandler
from application.handlers.cursor_handler import CursorHandler
from application.interfaces.storage import SessionStorage

import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class Application:
    """Main application class that manages all services and dependencies"""
    
    def __init__(self, config: Optional[Config] = None):
        self.config = config or Config()
        self.redis_client: Optional[redis.Redis] = None
        self.storage: Optional[SessionStorage] = None
        self.event_bus: Optional[SimpleEventBus] = None
        self.session_service: Optional[SessionService] = None
        self.cursor_service: Optional[CursorService] = None
        self.code_handler: Optional[CodeChangeHandler] = None
        self.cursor_handler: Optional[CursorHandler] = None
        self.websocket_handler: Optional[WebSocketHandler] = None
        self.broadcaster: Optional[WebSocketBroadcaster] = None
        
        # Create FastAPI app with lifespan
        self.app = FastAPI(
            title="CodeSpace Arena Collaboration Server",
            lifespan=self._lifespan
        )
        self._setup_middleware()
        self._setup_routes()
    
    @asynccontextmanager
    async def _lifespan(self, app: FastAPI) -> AsyncGenerator:
        """Lifespan context manager for proper startup/shutdown"""
        # Startup
        await self._initialize_services()
        yield
        # Shutdown
        await self._cleanup()
    
    async def _initialize_services(self):
        """Initialize all services with dependency injection"""
        # Event bus
        self.event_bus = SimpleEventBus()
        
        # Storage
        if self.config.enable_redis:
            try:
                self.redis_client = await redis.from_url(self.config.redis_url)
                await self.redis_client.ping()
                self.storage = RedisSessionStorage(self.redis_client)
                logger.info("Using Redis storage")
            except Exception as e:
                logger.warning(f"Redis not available: {e}. Using in-memory storage.")
                self.storage = InMemorySessionStorage()
        else:
            self.storage = InMemorySessionStorage()
        
        # Messaging
        self.broadcaster = WebSocketBroadcaster()
        
        # Domain services
        self.session_service = SessionService(self.event_bus)
        self.cursor_service = CursorService()
        
        # Application handlers
        self.code_handler = CodeChangeHandler(
            self.session_service, self.cursor_service,
            self.storage, self.broadcaster, self.event_bus
        )
        self.cursor_handler = CursorHandler(
            self.cursor_service, self.broadcaster, self.event_bus
        )
        
        # WebSocket handler
        self.websocket_handler = WebSocketHandler(
            self.session_service, self.code_handler,
            self.cursor_handler, self.broadcaster,
            self.cursor_service
        )
    
    async def _cleanup(self):
        """Cleanup resources on shutdown"""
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
            session = await self.session_service.create_session()
            await self.storage.save_session(session)
            return {"session_id": session.id}
        
        @self.app.websocket("/ws/{session_id}")
        async def websocket_endpoint(websocket: WebSocket, session_id: str):
            # Check if session exists
            session = await self.storage.get_session(session_id)
            if not session:
                # Try to create it if it doesn't exist
                session = await self.session_service.create_session(session_id)
                await self.storage.save_session(session)
            else:
                # Load session into memory if it's not there
                if session_id not in self.session_service.sessions:
                    self.session_service.sessions[session_id] = session
                    self.session_service.session_users[session_id] = []
            
            await self.websocket_handler.handle_connection(websocket, session_id)
        
        @self.app.get("/health")
        async def health():
            return {
                "status": "healthy",
                "sessions": len(self.session_service.sessions) if self.session_service else 0
            }
    
    def get_app(self) -> FastAPI:
        """Get the FastAPI application instance"""
        return self.app


application = Application()
app = application.get_app()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=application.config.host, port=application.config.port)
