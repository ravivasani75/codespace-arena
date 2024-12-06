from typing import Optional
from pydantic import BaseModel, Field

class CodeGenerationRequest(BaseModel):
    description: str = Field(..., min_length=1)
    language: str = Field(..., min_length=1)
    context: Optional[str] = None

class CodeGenerationResult(BaseModel):
    code: str
    explanation: str
    language: str
