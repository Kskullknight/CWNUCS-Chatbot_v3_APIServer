from typing import List, Dict
import faiss
import numpy as np
import traceback


class TitleRetriever:
    """제목만을 벡터화하여 검색하는 리트리버"""
    
    def __init__(self, documents: List[Dict], embedding_model, threshold: float = 0.5, top_k: int = 5):
        self.documents = documents
        self.embedding_model = embedding_model
        self.threshold = threshold
        self.top_k = top_k
        self.faiss_index = None
        self._build_index()
    
    def _build_index(self):
        """제목만으로 FAISS 인덱스 구축"""
        try:
            titles = [doc['title'] for doc in self.documents]
            
            print(f"[TitleRetriever] {len(titles)}개 제목 임베딩 생성 중...")
            title_embeddings = self.embedding_model.encode(titles)
            title_embeddings = title_embeddings.astype(np.float32)
            
            # L2 정규화
            faiss.normalize_L2(title_embeddings)
            
            # FAISS 인덱스 생성 (Inner Product for cosine similarity)
            dimension = title_embeddings.shape[1]
            self.faiss_index = faiss.IndexFlatL2(dimension)
            self.faiss_index.add(title_embeddings)
            
            print(f"[TitleRetriever] 인덱스 구축 완료 - {self.faiss_index.ntotal}개 제목")
            
        except Exception as e:
            print(f"[TitleRetriever] 인덱스 구축 중 오류: {e}")
            traceback.print_exc()
    
    def retrieve_documents(self, query: str) -> List[Dict]:
        """쿼리와 유사한 제목을 가진 문서 검색"""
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
                    self.documents[idx]['similarity_score'] = score
                    retrieved_docs.append(self.documents[idx])
                    
            
            # 점수 기준 정렬
            retrieved_docs.sort(key=lambda x: x['similarity_score'], reverse=True)
            
            print(f"[TitleRetriever] 검색 결과: {len(retrieved_docs)}개 문서")
            for doc in retrieved_docs[:5]:
                print(f"  - {doc['title'][:50]}... (유사도: {doc['similarity_score']:.3f})")
            
            return retrieved_docs
            
        except Exception as e:
            print(f"[TitleRetriever] 검색 중 오류: {e}")
            traceback.print_exc()
            return []
