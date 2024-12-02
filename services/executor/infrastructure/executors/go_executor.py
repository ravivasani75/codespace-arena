from typing import List
from infrastructure.executors.base import BaseLanguageExecutor

class GoExecutor(BaseLanguageExecutor):
    def prepare_command(self, code: str) -> List[str]: 
        # Go requires a file, so we create it inside container
        go_script = f'''
cat > /tmp/main.go << 'EOF'
{code}
EOF
cd /tmp && go run main.go
'''
        return ['sh', '-c', go_script]
