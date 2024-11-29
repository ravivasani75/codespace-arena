from typing import Dict, List, Callable, Type
from application.interfaces.event_bus import Event, EventBus
import asyncio

class SimpleEventBus(EventBus):
    def __init__(self):
        self.handlers: Dict[Type[Event], List[Callable]] = {}
    
    async def publish(self, event: Event) -> None:
        event_type = type(event)
        if event_type in self.handlers:
            for handler in self.handlers[event_type]:
                asyncio.create_task(handler(event))
    
    def subscribe(self, event_type: Type[Event], handler: Callable) -> None:
        if event_type not in self.handlers:
            self.handlers[event_type] = []
        self.handlers[event_type].append(handler)
