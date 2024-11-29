from abc import ABC, abstractmethod
from typing import Type, Callable, Any

class Event:
    pass

class EventBus(ABC):
    @abstractmethod
    async def publish(self, event: Event) -> None:
        pass
    
    @abstractmethod
    def subscribe(self, event_type: Type[Event], handler: Callable) -> None:
        pass
