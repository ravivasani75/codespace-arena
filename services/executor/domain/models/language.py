from dataclasses import dataclass
from typing import List, Optional

@dataclass
class LanguageConfig:
    name: str
    image: str
    command: str
    file_extension: str
    version: str
    memory_limit: str = "256m"
    timeout: int = 5
    
@dataclass
class LanguageSupport:
    languages: List[LanguageConfig]
    
    def get_config(self, language: str) -> Optional[LanguageConfig]: 
        return next((lang for lang in self.languages if lang.name == language), None)
 