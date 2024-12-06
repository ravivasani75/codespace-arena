from abc import ABC, abstractmethod
from typing import List, Dict
from domain.models.analysis import CodeAnalysisRequest, CodeAnalysisResult
from domain.models.generation import CodeGenerationRequest, CodeGenerationResult

class AIProvider(ABC):
    @abstractmethod
    async def analyze_code(self, request: CodeAnalysisRequest) -> CodeAnalysisResult:
        """Analyze code for issues"""
        pass
    
    @abstractmethod
    async def generate_code(self, request: CodeGenerationRequest) -> CodeGenerationResult:
        """Generate code from natural language"""
        pass
