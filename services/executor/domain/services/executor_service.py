from typing import Dict, List
from domain.models.execution import ExecutionRequest, ExecutionResult
from domain.models.language import LanguageSupport
from domain.exceptions import UnsupportedLanguageError
from application.interfaces.executor import LanguageExecutor

class ExecutorService:
    def __init__(self, language_support: LanguageSupport):
        self.language_support = language_support
    
    async def execute_code( 
        self, 
        request: ExecutionRequest,
        executors: Dict[str, LanguageExecutor]
    ) -> ExecutionResult:
        """Execute code using appropriate language executor"""
        # Validate language support
        language_config = self.language_support.get_config(request.language)
        if not language_config:
            raise UnsupportedLanguageError(
                f"Language '{request.language}' is not supported"
            )
        
        # Get executor for language
        executor = executors.get(request.language)
        if not executor:
            raise UnsupportedLanguageError(
                f"No executor found for language '{request.language}'"
            )
        
        # Execute code
        return await executor.execute(request)
    
    def get_supported_languages(self) -> List[str]:
        """Get list of supported languages"""
        return [lang.name for lang in self.language_support.languages]
