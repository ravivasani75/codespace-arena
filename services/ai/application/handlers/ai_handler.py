from fastapi import APIRouter, HTTPException, status
from domain.models.analysis import CodeAnalysisRequest, CodeAnalysisResult
from domain.models.generation import CodeGenerationRequest, CodeGenerationResult
from domain.services.code_analyzer import CodeAnalyzer
from domain.services.code_generator import CodeGenerator
from domain.exceptions import AIServiceError, ValidationError
import logging

logger = logging.getLogger(__name__)

class AIHandler:
    def __init__(self, analyzer: CodeAnalyzer, generator: CodeGenerator):
        self.analyzer = analyzer
        self.generator = generator
        self.router = APIRouter()
        self._setup_routes()
    
    def _setup_routes(self):
        self.router.post("/analyze", response_model=CodeAnalysisResult)(self.analyze_code)
        self.router.post("/natural-to-code", response_model=CodeGenerationResult)(self.generate_code)
    
    async def analyze_code(self, request: CodeAnalysisRequest) -> CodeAnalysisResult:
        """Analyze code endpoint"""
        try:
            logger.info(f"Analyzing {request.language} code for {request.analysis_type}")
            result = await self.analyzer.analyze(request)
            return result
        except ValidationError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e)
            )
        except AIServiceError as e:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=str(e)
            )
        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Internal server error"
            )
    
    async def generate_code(self, request: CodeGenerationRequest) -> CodeGenerationResult:
        """Generate code endpoint"""
        try:
            logger.info(f"Generating {request.language} code")
            result = await self.generator.generate(request)
            return result
        except ValidationError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e)
            )
        except AIServiceError as e:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=str(e)
            )
        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Internal server error"
            )
