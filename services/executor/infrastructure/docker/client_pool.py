import asyncio
from typing import Optional
import docker
from contextlib import asynccontextmanager
from domain.exceptions import DockerConnectionError

class DockerClientPool:
    def __init__(self, size: int = 10, socket_path: Optional[str] = None):
        self.size = size
        self.socket_path = socket_path
        self._clients = asyncio.Queue(maxsize=size)
        self._initialized = False
        
    async def initialize(self): 
        """Initialize the client pool"""
        if self._initialized:
            return
            
        for _ in range(self.size):
            try:
                client = await self._create_client()
                await self._clients.put(client)
            except Exception as e:
                raise DockerConnectionError(f"Failed to create Docker client: {e}")
        
        self._initialized = True
    
    async def _create_client(self) -> docker.DockerClient:
        """Create a new Docker client in executor"""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None,
            lambda: docker.DockerClient(base_url=self.socket_path) if self.socket_path 
            else docker.from_env()
        )
    
    @asynccontextmanager
    async def get_client(self):
        """Get a client from the pool"""
        client = await self._clients.get()
        try:
            yield client
        finally:
            await self._clients.put(client)
    
    async def close(self):
        """Close all clients in the pool"""
        while not self._clients.empty():
            client = await self._clients.get()
            client.close()
