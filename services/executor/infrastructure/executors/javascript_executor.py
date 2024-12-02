from typing import List
from infrastructure.executors.base import BaseLanguageExecutor

class JavaScriptExecutor(BaseLanguageExecutor): 
    def prepare_command(self, code: str) -> List[str]:
        return ['node', '-e', code]
