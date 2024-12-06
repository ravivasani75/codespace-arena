import asyncio
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import get_settings
from application.handlers.ai_handler import AIHandler
from domain.services.code_analyzer import CodeAnalyzer
from domain.services.code_generator import CodeGenerator
from infrastructure.providers.openai_provider import OpenAIProvider
from infrastructure.cache.redis_cache import RedisCache
from infrastructure.cache.memory_cache import MemoryCache

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

settings = get_settings()
app = FastAPI(title=settings.api_title)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global cache instance
cache = None

ai_provider = OpenAIProvider()
analyzer = CodeAnalyzer(ai_provider, None)
generator = CodeGenerator(ai_provider, None)
ai_handler = AIHandler(analyzer, generator)

# Include routes
app.include_router(ai_handler.router)

@app.on_event("startup")
async def startup():
    """Initialize resources on startup"""
    global cache
    logger.info("Starting AI service...")
    
    # Initialize cache
    if settings.redis_url:
        cache = RedisCache()
        await cache.connect()
    else:
        logger.warning("Using in-memory cache")
        cache = MemoryCache()
    
    # Update services with cache
    analyzer.cache = cache
    generator.cache = cache
    
    logger.info("AI service started successfully")

@app.on_event("shutdown")
async def shutdown():
    """Cleanup on shutdown"""
    logger.info("Shutting down AI service...")
    if isinstance(cache, RedisCache):
        await cache.disconnect()

@app.get("/health")
async def health():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "ai_enabled": bool(settings.openai_api_key),
        "cache_enabled": cache is not None
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=True
    )
