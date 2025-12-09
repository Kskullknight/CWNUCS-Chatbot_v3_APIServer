import queue
from abc import ABC, abstractmethod 
from collections.abc import AsyncGenerator


class BaseDisplayManager(ABC):
    def __init__(self):
        self.streaming_queue = queue.Queue()

    def update(self, chunk):
        self.streaming_queue.put(chunk) 
    
    @abstractmethod
    async def generate_streaming_response(self, query: str) -> AsyncGenerator[str, None]:
        pass