import os
import asyncio
import json
from typing import Dict, List, Optional
import openai
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import redis.asyncio as redis
import hashlib
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="CodeSpace Arena AI Service")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize OpenAI client
openai.api_key = os.getenv("OPENAI_API_KEY")
if not openai.api_key:
    logger.warning("OPENAI_API_KEY not set. AI features will be limited.")

# Redis for caching
redis_client = None

class CodeCompletionRequest(BaseModel):
    code: str
    language: str
    cursor_position: Dict[str, int]  # {lineNumber, column}
    context_lines: int = 10

class CodeAnalysisRequest(BaseModel):
    code: str
    language: str
    analysis_type: str  # "bugs", "performance", "security", "explanation"

class NaturalLanguageRequest(BaseModel):
    description: str
    language: str
    context: Optional[str] = None

@app.on_event("startup")
async def startup():
    """Initialize Redis connection"""
    global redis_client
    try:
        redis_client = await redis.from_url("redis://localhost:6379")
        await redis_client.ping()
        logger.info("Connected to Redis")
    except Exception as e:
        logger.warning(f"Redis not available: {e}")
        redis_client = None

@app.on_event("shutdown")
async def shutdown():
    """Close Redis connection"""
    if redis_client:
        await redis_client.close()

def get_cache_key(request_type: str, content: str) -> str:
    """Generate cache key for requests"""
    content_hash = hashlib.md5(content.encode()).hexdigest()
    return f"ai:{request_type}:{content_hash}"

async def get_cached_response(key: str) -> Optional[Dict]:
    """Get cached response from Redis"""
    if not redis_client:
        return None
    
    try:
        cached = await redis_client.get(key)
        if cached:
            return json.loads(cached)
    except Exception as e:
        logger.error(f"Cache get error: {e}")
    
    return None

async def cache_response(key: str, response: Dict, ttl: int = 3600):
    """Cache response in Redis"""
    if not redis_client:
        return
    
    try:
        await redis_client.set(
            key, 
            json.dumps(response),
            ex=ttl  # Expire after 1 hour
        )
    except Exception as e:
        logger.error(f"Cache set error: {e}")

@app.get("/health")
async def health():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "ai_enabled": bool(openai.api_key),
        "cache_enabled": bool(redis_client)
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002)
