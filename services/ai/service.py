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

@app.post("/complete")
async def code_completion(request: CodeCompletionRequest):
    """Get code completion suggestions"""
    if not openai.api_key:
        return {"suggestions": [], "error": "AI service not configured"}
    
    # Create cache key
    cache_key = get_cache_key(
        "completion",
        f"{request.code}:{request.cursor_position}:{request.language}"
    )
    
    # Check cache
    cached = await get_cached_response(cache_key)
    if cached:
        return cached
    
    try:
        # Extract context around cursor
        lines = request.code.split('\n')
        cursor_line = request.cursor_position['lineNumber'] - 1
        start_line = max(0, cursor_line - request.context_lines)
        end_line = min(len(lines), cursor_line + request.context_lines)
        
        context_before = '\n'.join(lines[start_line:cursor_line + 1])
        context_after = '\n'.join(lines[cursor_line + 1:end_line])
        
        # Create prompt
        prompt = f"""You are a code completion assistant. Given the following {request.language} code context, suggest the next logical code completion.

Code before cursor:
```{request.language}
{context_before}
```

Code after cursor:
```{request.language}
{context_after}
```

Provide 3 concise completion suggestions that would fit naturally at the cursor position. Return only the code to be inserted, no explanations."""

        # Call OpenAI
        response = await openai.ChatCompletion.acreate(
            model="gpt-4",
            messages=[
                {"role": "system", "content": "You are a helpful code completion assistant."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=150,
            temperature=0.3,
            n=1
        )
        
        # Parse suggestions
        suggestions_text = response.choices[0].message.content
        suggestions = [s.strip() for s in suggestions_text.split('\n') if s.strip()][:3]
        
        result = {
            "suggestions": suggestions,
            "confidence": 0.9
        }
        
        # Cache the result
        await cache_response(cache_key, result)
        
        return result
        
    except Exception as e:
        logger.error(f"OpenAI API error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/analyze")
async def analyze_code(request: CodeAnalysisRequest):
    """Analyze code for bugs, performance, security, or explanation"""
    if not openai.api_key:
        return {"analysis": "AI service not configured", "issues": []}
    
    # Create cache key
    cache_key = get_cache_key(
        f"analysis_{request.analysis_type}",
        f"{request.code}:{request.language}"
    )
    
    # Check cache
    cached = await get_cached_response(cache_key)
    if cached:
        return cached
    
    try:
        # Create analysis prompt based on type
        prompts = {
            "bugs": f"Analyze this {request.language} code for potential bugs, errors, or issues. List specific problems with line numbers.",
            "performance": f"Analyze this {request.language} code for performance issues. Suggest optimizations with specific examples.",
            "security": f"Analyze this {request.language} code for security vulnerabilities. List potential security issues with severity.",
            "explanation": f"Explain what this {request.language} code does in simple terms. Include the purpose and how it works."
        }
        
        prompt = prompts.get(request.analysis_type, prompts["explanation"])
        
        # Call OpenAI
        response = await openai.ChatCompletion.acreate(
            model="gpt-4",
            messages=[
                {"role": "system", "content": f"You are an expert {request.language} code analyzer."},
                {"role": "user", "content": f"{prompt}\n\nCode:\n```{request.language}\n{request.code}\n```"}
            ],
            max_tokens=500,
            temperature=0.3
        )
        
        analysis = response.choices[0].message.content
        
        # Parse issues if it's a bug/security analysis
        issues = []
        if request.analysis_type in ["bugs", "security", "performance"]:
            # Simple parsing - in production, use structured output
            lines = analysis.split('\n')
            for line in lines:
                if any(keyword in line.lower() for keyword in ['line', 'issue', 'error', 'problem']):
                    issues.append(line.strip())
        
        result = {
            "analysis": analysis,
            "issues": issues,
            "severity": "medium" if issues else "low"
        }
        
        # Cache the result
        await cache_response(cache_key, result, ttl=7200)  # Cache for 2 hours
        
        return result
        
    except Exception as e:
        logger.error(f"OpenAI API error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/natural-to-code")
async def natural_language_to_code(request: NaturalLanguageRequest):
    """Convert natural language description to code"""
    if not openai.api_key:
        return {"code": "# AI service not configured", "explanation": ""}
    
    try:
        # Create prompt
        context_part = f"\nExisting code context:\n```{request.language}\n{request.context}\n```" if request.context else ""
        
        prompt = f"""Convert the following natural language description into {request.language} code.
        
Description: {request.description}{context_part}

Provide clean, well-commented code that implements the described functionality. Include error handling where appropriate."""

        # Call OpenAI
        response = await openai.ChatCompletion.acreate(
            model="gpt-4",
            messages=[
                {"role": "system", "content": f"You are an expert {request.language} programmer. Generate clean, efficient code."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=800,
            temperature=0.2
        )
        
        generated_code = response.choices[0].message.content
        
        # Extract code from markdown if wrapped
        if "```" in generated_code:
            import re
            code_match = re.search(r'```(?:\w+)?\n(.*?)\n```', generated_code, re.DOTALL)
            if code_match:
                generated_code = code_match.group(1)
        
        return {
            "code": generated_code,
            "explanation": "Generated from natural language description"
        }
        
    except Exception as e:
        logger.error(f"OpenAI API error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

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
