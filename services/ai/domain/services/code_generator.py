from typing import Optional
from application.interfaces.ai_provider import AIProvider
from application.interfaces.cache import Cache
from domain.models.generation import CodeGenerationRequest, CodeGenerationResult
from domain.exceptions import AIServiceError
import logging

logger = logging.getLogger(__name__)

class CodeGenerator:
    def __init__(self, ai_provider: AIProvider, cache: Optional[Cache] = None):
        self.ai_provider = ai_provider
        self.cache = cache
    
    async def generate(self, request: CodeGenerationRequest) -> CodeGenerationResult:
        """Generate code from natural language"""
        try:
            result = await self.ai_provider.generate_code(request)
            return result
        except Exception as e:
            logger.error(f"Code generation failed: {str(e)}")
            raise AIServiceError(f"Code generation failed: {str(e)}")
