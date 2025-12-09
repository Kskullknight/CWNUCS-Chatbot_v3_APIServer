from abc import ABC, abstractmethod 
from typing import List
from dataclasses import dataclass

from app.core.RAG.documents.BaseDocument import BaseDocument

@dataclass
class BaseReader(ABC):
    
    @abstractmethod
    def _load_document(self) -> bool:
        """
        데이터에서 사용가능한 문서로 변환
        
        :param self: Description
        :return: Description
        :rtype: bool
        """
        pass
    
    @abstractmethod
    def get_all_document(self) -> List[BaseDocument]:
        """
        모든 공지사항 반환
        
        Returns:
            List[Dict]: 전체 공지사항 배열
        """
        pass

