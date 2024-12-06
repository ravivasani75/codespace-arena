import hashlib
from typing import Optional
from application.interfaces.ai_provider import AIProvider
from application.interfaces.cache import Cache
from domain.models.analysis import CodeAnalysisRequest, CodeAnalysisResult
from domain.exceptions import AIServiceError
import logging

logger = logging.getLogger(__name__)

class CodeAnalyzer:
    def __init__(self, ai_provider: AIProvider, cache: Optional[Cache] = None):
        self.ai_provider = ai_provider
        self.cache = cache
    
    async def analyze(self, request: CodeAnalysisRequest) -> CodeAnalysisResult:
        """Analyze code with caching support"""
        # Try cache first
        if self.cache:
            cache_key = self._get_cache_key(request)
            cached_result = await self._get_from_cache(cache_key)
            if cached_result:
                logger.info(f"Cache hit for analysis: {request.analysis_type}")
                return cached_result
        
        # Perform analysis
        try:
            result = await self.ai_provider.analyze_code(request)
            
            # Cache the result
            if self.cache:
                await self._save_to_cache(cache_key, result)
            
            return result
        except Exception as e:
            logger.error(f"Analysis failed: {str(e)}")
            raise AIServiceError(f"Code analysis failed: {str(e)}")
    
    def _get_cache_key(self, request: CodeAnalysisRequest) -> str:
        """Generate cache key for request"""
        content = f"{request.code}:{request.language}"
        content_hash = hashlib.md5(content.encode()).hexdigest()
        return f"ai:analysis_{request.analysis_type.value}:{content_hash}"
    
    async def _get_from_cache(self, key: str) -> Optional[CodeAnalysisResult]:
        """Get result from cache"""
        try:
            cached_data = await self.cache.get(key)
            if cached_data:
                return CodeAnalysisResult(**cached_data)
        except Exception as e:
            logger.warning(f"Cache get failed: {e}")
        return None
    
    async def _save_to_cache(self, key: str, result: CodeAnalysisResult) -> None:
        """Save result to cache"""
        try:
            await self.cache.set(key, result.model_dump())
        except Exception as e:
            logger.warning(f"Cache set failed: {e}")
