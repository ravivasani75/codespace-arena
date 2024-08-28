import docker
import tempfile
import os
import time
import json
from typing import Dict, Any
import asyncio

class CodeExecutor:
    def __init__(self):
        try:
            self.client = docker.from_env()
            # Test connection
            self.client.ping()
            print("✓ Docker connection successful")
        except Exception as e:
            print(f"❌ Docker connection failed: {e}")
            print("\nPlease ensure:")
            print("1. Docker Desktop is running")
            print("2. You have permissions to access Docker")
            print("3. If using WSL, Docker Desktop WSL integration is enabled")
            raise
        self.supported_languages = {
            'python': {
                'image': 'python:3.11-slim',
                'command': 'python',
                'file_extension': '.py'
            },
            'javascript': {
                'image': 'node:18-alpine',
                'command': 'node',
                'file_extension': '.js'
            },
            'go': {
                'image': 'golang:1.21-alpine',
                'command': 'go run',
                'file_extension': '.go'
            }
        }
    
    async def execute_code(self, code: str, language: str, timeout: int = 5) -> Dict[str, Any]:
        """Execute code in a Docker container and return results"""
        if language not in self.supported_languages:
            return {
                'success': False,
                'error': f'Unsupported language: {language}',
                'output': '',
                'execution_time': 0
            }
        
        lang_config = self.supported_languages[language]
        
        # Create temporary file with code
        with tempfile.NamedTemporaryFile(
            mode='w',
            suffix=lang_config['file_extension'],
            delete=False
        ) as f:
            f.write(code)
            temp_file = f.name
        
        try:
            start_time = time.time()
            
            # Run container
            container = self.client.containers.run(
                image=lang_config['image'],
                command=f"{lang_config['command']} /code/{os.path.basename(temp_file)}",
                volumes={
                    os.path.dirname(temp_file): {
                        'bind': '/code',
                        'mode': 'ro'
                    }
                },
                detach=True,
                mem_limit='256m',
                cpu_quota=50000,  # 50% of a CPU
                remove=False,  # Don't auto-remove so we can get stats
                network_disabled=True,  # Security: no network access
            )
            
            # Wait for completion or timeout
            try:
                result = container.wait(timeout=timeout)
                output = container.logs().decode('utf-8')
                execution_time = time.time() - start_time
                
                # Get stats before container is removed
                memory_stats = {'memory_mb': 0, 'cpu_percent': 0}
                try:
                    # Only get stats if container still exists
                    memory_stats = self._get_container_stats(container)
                except:
                    pass  # Container already removed, use default stats
                
                # Clean up container
                try:
                    container.remove()
                except:
                    pass
                
                return {
                    'success': result['StatusCode'] == 0,
                    'output': output,
                    'error': '' if result['StatusCode'] == 0 else output,
                    'execution_time': execution_time,
                    'memory_usage': memory_stats
                }
            except Exception as e:
                try:
                    container.stop()
                    container.remove()
                except:
                    pass  # Container might already be removed
                return {
                    'success': False,
                    'output': '',
                    'error': f'Execution timeout ({timeout}s exceeded)',
                    'execution_time': timeout
                }
                
        finally:
            # Cleanup
            if os.path.exists(temp_file):
                os.unlink(temp_file)
    
    def _get_container_stats(self, container) -> Dict[str, Any]:
        """Get container resource usage stats"""
        try:
            stats = container.stats(stream=False)
            memory_usage = stats['memory_stats'].get('usage', 0) / 1024 / 1024  # Convert to MB
            return {
                'memory_mb': round(memory_usage, 2),
                'cpu_percent': self._calculate_cpu_percent(stats)
            }
        except:
            return {'memory_mb': 0, 'cpu_percent': 0}
    
    def _calculate_cpu_percent(self, stats: Dict) -> float:
        """Calculate CPU usage percentage from Docker stats"""
        try:
            cpu_delta = stats['cpu_stats']['cpu_usage']['total_usage'] - \
                       stats['precpu_stats']['cpu_usage']['total_usage']
            system_delta = stats['cpu_stats']['system_cpu_usage'] - \
                          stats['precpu_stats']['system_cpu_usage']
            
            if system_delta > 0 and cpu_delta > 0:
                cpu_percent = (cpu_delta / system_delta) * 100.0
                return round(cpu_percent, 2)
        except:
            pass
        return 0.0

# Test the executor
async def test_executor():
    executor = CodeExecutor()
    
    # Test Python
    python_code = """
print("Hello from Python!")
for i in range(5):
    print(f"Number: {i}")
"""
    result = await executor.execute_code(python_code, 'python')
    print("Python Result:", json.dumps(result, indent=2))
    
    # Test JavaScript
    js_code = """
console.log("Hello from JavaScript!");
for (let i = 0; i < 5; i++) {
    console.log(`Number: ${i}`);
}
"""
    result = await executor.execute_code(js_code, 'javascript')
    print("\nJavaScript Result:", json.dumps(result, indent=2))

if __name__ == "__main__":
    asyncio.run(test_executor())