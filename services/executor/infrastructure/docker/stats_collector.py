import time
from typing import Dict, Any, Optional
import docker

class StatsCollector:
    """Collects container stats in a way that works with short-lived containers"""
    
    @staticmethod
    def collect_stats(container: docker.models.containers.Container) -> Dict[str, Any]:
        """
        Collect stats with retry logic for short-lived containers
        """
        max_retries = 3
        retry_delay = 0.1
        
        for attempt in range(max_retries):
            try:
                # For very short executions, container might be gone
                container.reload() 
                
                # Stream=False gives us a single stats snapshot
                stats = container.stats(stream=False)
                
                if stats:
                    return {
                        'memory_stats': stats.get('memory_stats', {}),
                        'cpu_stats': stats.get('cpu_stats', {}),
                        'precpu_stats': stats.get('precpu_stats', {})
                    }
            except docker.errors.NotFound:
                # Container already removed
                break
            except Exception:
                if attempt < max_retries - 1:
                    time.sleep(retry_delay)
                    continue
                break
        
        return {
            'memory_stats': {},
            'cpu_stats': {},
            'precpu_stats': {}
        }
