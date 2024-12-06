class AIServiceError(Exception):
    """Base exception for AI service"""
    pass

class AIProviderError(AIServiceError):
    """Error from AI provider (OpenAI)"""
    pass

class CacheError(AIServiceError):
    """Error from cache operations"""
    pass

class ValidationError(AIServiceError):
    """Validation error"""
    pass

class RateLimitError(AIServiceError):
    """Rate limit exceeded"""
    pass
