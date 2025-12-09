from typing import List, Dict
import faiss
import numpy as np
import traceback


from APIServer.RAG.retriever.BaseRetriever import BaseRetriver, RetriverItem


class CombinedRetriever(BaseRetriver):
    """제목과 내용을 결합하여 검색하는 리트리버"""
    
    def __init__(self, documents: List[Dict], embedding_model, 
                 threshold: float = 0.5, top_k: int = 5):
        self.documents = documents
        self.embedding_model = embedding_model
        self.threshold = threshold
        self.top_k = top_k
        self.faiss_index = None
        self._build_index()
    
    def _format_document(self, doc: Dict) -> str:
        """제목과 내용을 형식화하여 결합"""
        title = doc['title']
        metadata = doc.get('metadata', {})
        content = doc['full_text']
        
        # 메타데이터 포맷팅
        metadata_str = ""
        if metadata:
            metadata_items = []
            for key, value in metadata.items():
                if value:
                    metadata_items.append(f"{key}: {value}")
            if metadata_items:
                metadata_str = " | ".join(metadata_items) + "\n"
        
        # 제목, 메타데이터, 내용 결합
        combined_text = f"제목: {title}\n{metadata_str}\n{content}"
        
        return combined_text
    

    
    def retrieve_documents(self, query: str) -> List[RetriverItem]:
        """쿼리와 유사한 결합 문서 검색"""
        try:
            # 쿼리 임베딩
            query_embedding = self.embedding_model.encode([query])
            query_embedding = query_embedding.astype(np.float32)
            faiss.normalize_L2(query_embedding)
            
            # 검색 수행
            k = min(self.top_k, self.faiss_index.ntotal)
            scores, indices = self.faiss_index.search(query_embedding, k)
            
            # 결과 정리
            retrieved_docs = []
            for score, idx in zip(scores[0], indices[0]):
                if idx == -1:
                    continue
                
                if score >= self.threshold:
                    doc = self.documents[idx]
                    retrieved_doc = {
                        'doc_id': idx,
                        'title': doc['title'],
                        'content': doc['full_text'],
                        'metadata': doc.get('metadata', {}),
                        'similarity_score': float(score)
                    }
                    retrieved_docs.append(retrieved_doc)
            
            # 점수 기준 정렬
            retrieved_docs.sort(key=lambda x: x['similarity_score'], reverse=True)
            
            print(f"[CombinedRetriever] 검색 결과: {len(retrieved_docs)}개 문서")
            for doc in retrieved_docs[:5]:
                print(f"  - {doc['title'][:50]}... (유사도: {doc['similarity_score']:.3f})")
            
            return retrieved_docs
            
        except Exception as e:
            print(f"[CombinedRetriever] 검색 중 오류: {e}")
            traceback.print_exc()
            return []