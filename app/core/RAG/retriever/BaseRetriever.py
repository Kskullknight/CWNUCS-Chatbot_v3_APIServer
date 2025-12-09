from abc import ABC, abstractmethod 
from typing import List

from app.core.RAG.documents.BaseDocument import BaseDocument

class BaseRetriever(ABC):
    
    @abstractmethod
    def retrieve_documents(self, query: str) -> List[BaseDocument]:
        pass

