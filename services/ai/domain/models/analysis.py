from enum import Enum
from typing import List, Optional, Union
from pydantic import BaseModel, Field, validator

class AnalysisType(str, Enum):
    BUGS = "bugs"
    PERFORMANCE = "performance"
    SECURITY = "security"
    EXPLANATION = "explanation"

class CodeAnalysisRequest(BaseModel):
    code: str = Field(..., min_length=1)
    language: str = Field(..., min_length=1)
    analysis_type: Union[AnalysisType, str]
    
    @validator('analysis_type')
    def validate_analysis_type(cls, v):
        if isinstance(v, str):
            try:
                return AnalysisType(v.lower())
            except ValueError:
                return AnalysisType.EXPLANATION
        return v

class CodeAnalysisResult(BaseModel):
    analysis: str
    issues: List[str] = []
    severity: str = "low"
