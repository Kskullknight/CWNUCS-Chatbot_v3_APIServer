from abc import ABC, abstractmethod 

from app.core.RAG.documents.BaseDocument import BaseDocument

class BaseReranker(ABC):

    @abstractmethod
    def rerank_documents(self, query:str, documents: list[BaseDocument]) -> list[BaseDocument]:
        """
        기본적으로 쿼리하고 문서 내용은 필요함
        
        :param self: Description
        :param documents: Description
        :type documents: list[Base]
        :return: Description
        :rtype: Any
        """
        pass