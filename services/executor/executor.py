import docker
import tempfile
import os
import time
import json
from typing import Dict, Any
import asyncio
import shutil

class CodeExecutor:
    def __init__(self):
        try:
            # Try different connection methods for Mac compatibility
            try:
                self.client = docker.from_env()
            except:
                # On Mac, sometimes we need to specify the socket explicitly
                self.client = docker.DockerClient(base_url='unix://var/run/docker.sock')
            
            # Test connection
            self.client.ping()
            print("✓ Docker connection successful")
        except Exception as e:
            print(f"❌ Docker connection failed: {e}")
            print("\nPlease ensure:")
            print("1. Docker Desktop is running")
            print("2. You have permissions to access Docker")
            print("3. On Mac: Docker Desktop > Settings > Advanced > Enable default Docker socket")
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
                'execution_time': 0,
                'memory_usage': {'memory_mb': 0, 'cpu_percent': 0}
            }
        
        lang_config = self.supported_languages[language]
        
        try:
            start_time = time.time()
            
            # Simple approach: pass code directly to interpreter
            if language == 'python':
                result = self.client.containers.run(
                    image=lang_config['image'],
                    command=['python', '-c', code],
                    remove=True,
                    mem_limit='256m',
                    network_disabled=True,
                    stdout=True,
                    stderr=True
                )
            elif language == 'javascript':
                result = self.client.containers.run(
                    image=lang_config['image'],
                    command=['node', '-e', code],
                    remove=True,
                    mem_limit='256m',
                    network_disabled=True,
                    stdout=True,
                    stderr=True
                )
            elif language == 'go':
                # Go needs a file, so we create it inside the container
                go_code = f'''
cat > /tmp/main.go << 'EOF'
{code}
EOF
cd /tmp && go run main.go
'''
                result = self.client.containers.run(
                    image=lang_config['image'],
                    command=['sh', '-c', go_code],
                    remove=True,
                    mem_limit='256m',
                    network_disabled=True,
                    stdout=True,
                    stderr=True
                )
            
            execution_time = time.time() - start_time
            
            # Decode output
            output = result.decode('utf-8') if isinstance(result, bytes) else str(result)
            
            return {
                'success': True,
                'output': output,
                'error': '',
                'execution_time': execution_time,
                'memory_usage': {'memory_mb': 0, 'cpu_percent': 0}  # Stats not available with remove=True
            }
            
        except docker.errors.ContainerError as e:
            # Container exited with non-zero code
            return {
                'success': False,
                'output': '',
                'error': e.stderr.decode('utf-8') if e.stderr else str(e),
                'execution_time': time.time() - start_time,
                'memory_usage': {'memory_mb': 0, 'cpu_percent': 0}
            }
        except Exception as e:
            # Other errors
            return {
                'success': False,
                'output': '',
                'error': str(e),
                'execution_time': 0,
                'memory_usage': {'memory_mb': 0, 'cpu_percent': 0}
            }
            
            # Wait for completion or timeout
            try:
                result = container.wait(timeout=timeout)
                output = container.logs().decode('utf-8')
                execution_time = time.time() - start_time
                
                # Get stats before removing container
                memory_stats = {'memory_mb': 0, 'cpu_percent': 0}
                try:
                    # For very quick executions, the container might not have enough time
                    # to generate meaningful stats. Let's try to get them anyway.
                    container.reload()  # Refresh container state
                    memory_stats = self._get_container_stats(container)
                except Exception as e:
                    print(f"Could not get container stats: {e}")
                
                # Clean up container
                try:
                    container.remove(force=True)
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
                    
    def _get_container_stats(self, container) -> Dict[str, Any]:
        """Get container resource usage stats
        
        TODO: Stats collection needs improvement - currently returns 0 for short executions
        Possible solutions:
        - Use cgroups directly
        - Implement custom monitoring inside container
        - Use docker stats stream API
        """
        try:
            # Current implementation doesn't reliably capture stats for quick executions
            stats = container.stats(stream=False)
            
            # Calculate memory usage
            memory_stats = stats.get('memory_stats', {})
            memory_usage = memory_stats.get('usage', 0)
            memory_limit = memory_stats.get('limit', 0)
            
            # Convert to MB
            memory_mb = memory_usage / 1024 / 1024 if memory_usage else 0
            
            # Calculate CPU percentage
            cpu_percent = self._calculate_cpu_percent(stats)
            
            return {
                'memory_mb': round(memory_mb, 2),
                'cpu_percent': cpu_percent,
                'memory_limit_mb': round(memory_limit / 1024 / 1024, 2) if memory_limit else 256
            }
        except Exception as e:
            print(f"Error getting container stats: {e}")
            return {'memory_mb': 0, 'cpu_percent': 0, 'memory_limit_mb': 256}
    
    def _calculate_cpu_percent(self, stats: Dict) -> float:
        """Calculate CPU usage percentage from Docker stats"""
        try:
            cpu_stats = stats.get('cpu_stats', {})
            precpu_stats = stats.get('precpu_stats', {})
            
            # Get CPU usage
            cpu_usage = cpu_stats.get('cpu_usage', {})
            precpu_usage = precpu_stats.get('cpu_usage', {})
            
            total_usage = cpu_usage.get('total_usage', 0)
            prev_total = precpu_usage.get('total_usage', 0)
            
            # Get system CPU usage
            system_usage = cpu_stats.get('system_cpu_usage', 0)
            prev_system = precpu_stats.get('system_cpu_usage', 0)
            
            # Calculate deltas
            cpu_delta = total_usage - prev_total
            system_delta = system_usage - prev_system
            
            # Calculate percentage
            if system_delta > 0 and cpu_delta > 0:
                # Number of CPU cores
                num_cpus = len(cpu_usage.get('percpu_usage', [1]))
                cpu_percent = (cpu_delta / system_delta) * num_cpus * 100.0
                return round(cpu_percent, 2)
                
        except Exception as e:
            print(f"Error calculating CPU percent: {e}")
            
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