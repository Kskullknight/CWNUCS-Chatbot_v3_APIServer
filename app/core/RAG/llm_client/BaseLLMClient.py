from abc import ABC, abstractmethod 
from typing import AsyncIterator

class BaseLLMClient(ABC):

    @abstractmethod
    def call_llm_stream(self, prompt) -> AsyncIterator[str]:
        pass


    # @abstractmethod
    # def call_llm(self, prompt) -> str:
    #     pass
