import openai
import re
from typing import List
from application.interfaces.ai_provider import AIProvider
from domain.models.analysis import (
    CodeAnalysisRequest, CodeAnalysisResult, AnalysisType
)
from domain.models.generation import CodeGenerationRequest, CodeGenerationResult
from domain.exceptions import AIProviderError
from infrastructure.prompts.templates import get_analysis_prompt, get_generation_prompt
from config import get_settings
import logging

logger = logging.getLogger(__name__)

class OpenAIProvider(AIProvider):
    def __init__(self):
        settings = get_settings()
        self.api_key = settings.openai_api_key
        self.model = settings.openai_model
        self.max_tokens = settings.openai_max_tokens
        self.temperature = settings.openai_temperature
        self.max_issues = settings.max_issues_per_analysis
        
        if self.api_key:
            openai.api_key = self.api_key
        else:
            logger.warning("OpenAI API key not configured")
    
    async def analyze_code(self, request: CodeAnalysisRequest) -> CodeAnalysisResult:
        """Analyze code using OpenAI"""
        if not self.api_key:
            return CodeAnalysisResult(
                analysis="AI service not configured - add OPENAI_API_KEY to .env",
                issues=[],
                severity="low"
            )
        
        try:
            prompt = get_analysis_prompt(request.analysis_type, request.language)
            
            response = await openai.ChatCompletion.acreate(
                model=self.model,
                messages=[
                    {
                        "role": "system", 
                        "content": f"You are a professional {request.language} code analyzer. "
                                  f"Provide only technical, appropriate responses."
                    },
                    {
                        "role": "user", 
                        "content": f"{prompt}\n\nCode:\n```{request.language}\n{request.code}\n```"
                    }
                ],
                max_tokens=500,
                temperature=self.temperature
            )
            
            analysis = response.choices[0].message.content
            issues = self._parse_issues(analysis, request.analysis_type)
            
            return CodeAnalysisResult(
                analysis=analysis,
                issues=issues[:self.max_issues],
                severity=self._determine_severity(issues),
                analysis_type=request.analysis_type
            )
            
        except openai.error.OpenAIError as e:
            logger.error(f"OpenAI API error: {e}")
            raise AIProviderError(f"AI analysis failed: {str(e)}")
        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            raise AIProviderError(f"Analysis failed: {str(e)}")
    
    async def generate_code(self, request: CodeGenerationRequest) -> CodeGenerationResult:
        """Generate code using OpenAI"""
        if not self.api_key:
            return CodeGenerationResult(
                code="# AI service not configured - add OPENAI_API_KEY to .env",
                explanation="",
                language=request.language
            )
        
        try:
            prompt = get_generation_prompt(
                request.language, 
                request.description, 
                request.context or ""
            )
            
            response = await openai.ChatCompletion.acreate(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": f"You are a professional {request.language} programmer. "
                                  f"Generate ONLY clean, appropriate, educational code."
                    },
                    {"role": "user", "content": prompt}
                ],
                max_tokens=self.max_tokens,
                temperature=0.2
            )
            
            generated_code = response.choices[0].message.content
            
            # Extract code from markdown if wrapped
            generated_code = self._extract_code_from_markdown(generated_code)
            
            return CodeGenerationResult(
                code=generated_code,
                explanation="Generated from natural language description",
                language=request.language
            )
            
        except openai.error.OpenAIError as e:
            logger.error(f"OpenAI API error: {e}")
            raise AIProviderError(f"Code generation failed: {str(e)}")
        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            raise AIProviderError(f"Generation failed: {str(e)}")
    
    def _parse_issues(self, analysis: str, analysis_type: AnalysisType) -> List[str]:
        """Parse issues from analysis text"""
        issues = []
        
        if analysis_type in [AnalysisType.BUGS, AnalysisType.SECURITY, AnalysisType.PERFORMANCE]:
            lines = analysis.split('\n')
            in_issues_section = False
            
            section_keywords = {
                AnalysisType.BUGS: ['ISSUES:'],
                AnalysisType.SECURITY: ['VULNERABILITIES:'],
                AnalysisType.PERFORMANCE: ['IMPROVEMENTS:']
            }
            
            for line in lines:
                line = line.strip()
                
                if any(keyword in line.upper() for keyword in section_keywords.get(analysis_type, [])):
                    in_issues_section = True
                    continue
                
                if in_issues_section and line.startswith('- '):
                    issue_text = line[2:].strip()
                    
                    no_issue_keywords = [
                        'no issues', 'no vulnerabilities', 'no improvements',
                        'no performance issues', 'no security', 'no bugs',
                        'there are no', 'none found', 'none present'
                    ]
                    
                    if issue_text and not any(keyword in issue_text.lower() for keyword in no_issue_keywords):
                        if not issue_text.startswith('```'): 
                            issues.append(issue_text)
            
        return issues
    
    def _determine_severity(self, issues: List[str]) -> str: 
        """Determine overall severity based on issues"""
        if not issues:
            return "low"
        elif len(issues) <= 2:
            return "medium"
        else:
            return "high"
    
    def _extract_code_from_markdown(self, text: str) -> str:
        """Extract code from markdown code blocks"""
        if "```" in text:
            code_match = re.search(r'```(?:\w+)?\n(.*?)\n```', text, re.DOTALL)
            if code_match:
                return code_match.group(1)
        return text
