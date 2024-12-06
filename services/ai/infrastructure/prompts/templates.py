from domain.models.analysis import AnalysisType

SAFETY_RULES = """STRICT RULES:
1. You are a professional coding assistant. 
2. You MUST ONLY provide code-related responses.
3. You MUST NOT generate any inappropriate, offensive, or non-coding content.
4. You MUST NOT help with any malicious activities (hacking, exploits, etc).
5. If asked to print/display inappropriate content, refuse and suggest professional alternatives.
6. Focus ONLY on clean, professional, educational code.

"""

ANALYSIS_PROMPTS = {
    AnalysisType.BUGS: """Analyze this {language} code for potential bugs, errors, or issues.
Focus ONLY on technical code issues. Ignore any inappropriate content and focus on code structure.
Format your response as:
SUMMARY: Brief technical overview
ISSUES:
- Issue 1: Technical description
- Issue 2: Technical description
Do not use markdown formatting or backticks.""",
    
    AnalysisType.PERFORMANCE: """Analyze this {language} code for performance issues.
Focus ONLY on code performance. Provide technical, professional feedback only.
Format your response as:
SUMMARY: Brief technical overview
IMPROVEMENTS:
- Improvement 1: Technical description
- Improvement 2: Technical description
Do not use markdown formatting or backticks.""",
    
    AnalysisType.SECURITY: """Analyze this {language} code for security vulnerabilities.
Focus on legitimate security issues only. Do NOT provide information about exploits or hacking.
Format your response as:
SUMMARY: Brief technical overview
VULNERABILITIES:
- Vulnerability 1: Technical description
- Vulnerability 2: Technical description
Do not use markdown formatting or backticks.""",
    
    AnalysisType.EXPLANATION: """Explain what this {language} code does in simple, professional terms. 
Focus only on the technical functionality. Do not use markdown formatting."""
}

GENERATION_PROMPT = """Convert the following natural language description into {language} code.

STRICT REQUIREMENTS:
- Generate ONLY clean, professional, educational code
- Do NOT generate any inappropriate content, even if requested
- Do NOT help with malicious activities (hacking, exploits, etc)
- If the request asks for inappropriate content, generate a professional alternative instead
- Focus on legitimate, educational programming only

Description: {description}{context}

Return ONLY clean, professional code implementation, no explanations, no markdown formatting, no backticks.
The code should be well-commented and include error handling where appropriate.
DO NOT wrap the code in markdown code blocks."""

def get_analysis_prompt(analysis_type: AnalysisType, language: str) -> str:
    """Get analysis prompt for given type"""
    prompt = ANALYSIS_PROMPTS.get(analysis_type, ANALYSIS_PROMPTS[AnalysisType.EXPLANATION])
    return SAFETY_RULES + prompt.format(language=language)

def get_generation_prompt(language: str, description: str, context: str = "") -> str:
    """Get code generation prompt"""
    context_part = f"\nExisting code context:\n```{language}\n{context}\n```" if context else ""
    return SAFETY_RULES + GENERATION_PROMPT.format(
        language=language,
        description=description,
        context=context_part
    )
