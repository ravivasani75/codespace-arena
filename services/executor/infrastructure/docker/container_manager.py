import asyncio
from typing import Dict, Any, List
import docker
from domain.models.execution import ExecutionStats
from domain.exceptions import ContainerError, ExecutionTimeoutError
from infrastructure.docker.stats_collector import StatsCollector

class ContainerManager:
    def __init__(self, client: docker.DockerClient):
        self.client = client
        
    async def run_container(
        self,
        image: str,
        command: List[str],
        timeout: int,
        memory_limit: str
    ) -> Dict[str, Any]:
        """Run a container and return results"""
        loop = asyncio.get_event_loop()
        
        try:
            # Run container in executor to avoid blocking
            result = await loop.run_in_executor(
                None,
                self._run_container_sync,
                image,
                command,
                timeout,
                memory_limit
            )
            return result
        except asyncio.TimeoutError:
            raise ExecutionTimeoutError(f"Execution exceeded {timeout}s timeout")
        except Exception as e:
            raise ContainerError(f"Container execution failed: {e}")
    
    def _run_container_sync(
        self,
        image: str,
        command: List[str],
        timeout: int,
        memory_limit: str
    ) -> Dict[str, Any]:
        """Synchronous container execution"""
        container = None
        try:
            # Create and start container
            container = self.client.containers.create(
                image=image,
                command=command,
                mem_limit=memory_limit,
                network_disabled=True,
                detach=True
            )
            container.start()
            
            # Wait for completion
            result = container.wait(timeout=timeout)
            logs = container.logs(stdout=True, stderr=True)
            
            # Get stats before removal
            stats = self._get_container_stats(container)
            
            return {
                'exit_code': result['StatusCode'],
                'output': logs.decode('utf-8'),
                'stats': stats
            }
        finally:
            if container:
                try:
                    container.remove(force=True)
                except:
                    pass

    def _get_container_stats(self, container) -> ExecutionStats:
        """Get container resource usage stats"""
        try:
            # Use stats collector for better reliability
            raw_stats = StatsCollector.collect_stats(container)
            
            # Calculate memory usage 
            memory_stats = raw_stats.get('memory_stats', {})
            memory_usage = memory_stats.get('usage', 0)
            memory_limit = memory_stats.get('limit', 0)
            memory_mb = memory_usage / 1024 / 1024 if memory_usage else 0
            
            # Calculate CPU percentage
            cpu_percent = self._calculate_cpu_percent(raw_stats)
            
            return ExecutionStats(
                memory_mb=round(memory_mb, 2),
                cpu_percent=cpu_percent,
                memory_limit_mb=round(memory_limit / 1024 / 1024, 2) if memory_limit else 256
            )
        except Exception as e:
            print(f"Error getting container stats: {e}")
            return ExecutionStats(memory_mb=0, cpu_percent=0, memory_limit_mb=256)
    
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
