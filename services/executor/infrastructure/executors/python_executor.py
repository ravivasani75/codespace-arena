from typing import List
from infrastructure.executors.base import BaseLanguageExecutor

class PythonExecutor(BaseLanguageExecutor): 
    def prepare_command(self, code: str) -> List[str]:
        return ['python', '-c', code]
