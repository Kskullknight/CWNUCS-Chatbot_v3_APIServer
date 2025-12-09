from typing import List, Dict
import faiss
import numpy as np
import traceback

from app.core.RAG.retriever.BaseRetriever import BaseRetriever
from app.core.RAG.documents.BaseDocument import BaseDocument


class ChunkRetriever(BaseRetriever):
    """본문을 청크로 나누어 검색하는 리트리버"""
    
    def __init__(self, documents: List[BaseDocument], embedding_model, 
                 chunk_size: int = 500, overlap_size: int = 100,
                 threshold: float = 0.5, top_k: int = 5):
        self.documents = documents
        self.embedding_model = embedding_model
        self.chunk_size = chunk_size
        self.overlap_size = overlap_size
        self.threshold = threshold
        self.top_k = top_k
        self.chunks = []
        self.faiss_index = None
        self._build_chunks_and_index()
    
    def _create_chunks(self, text: str, doc_id: int, title: str) -> List[Dict]:
        """텍스트를 청크로 분할"""
        chunks = []
        start = 0
        
        while start < len(text):
            end = start + self.chunk_size
            chunk_text = text[start:end]
            
            if chunk_text.strip():  # 빈 청크 제외
                chunk = {
                    'text': chunk_text,
                    'doc_id': doc_id,
                    'title': title,
                    'start_pos': start,
                    'end_pos': end
                }
                chunks.append(chunk)
            
            start += (self.chunk_size - self.overlap_size)
        
        return chunks
    
    def _build_chunks_and_index(self):
        """문서를 청크로 분할하고 FAISS 인덱스 구축"""
        try:
            # 모든 문서를 청크로 분할
            for idx, doc in enumerate(self.documents):
                doc_chunks = self._create_chunks(
                    doc.content, 
                    idx, 
                    doc.title,
                )
                self.chunks.extend(doc_chunks)
            
            print(f"[ChunkRetriever] {len(self.documents)}개 문서에서 {len(self.chunks)}개 청크 생성")
            
            # 청크 텍스트 임베딩
            chunk_texts = [chunk['text'] for chunk in self.chunks]
            chunk_embeddings = self.embedding_model.encode(chunk_texts)
            chunk_embeddings = chunk_embeddings.astype(np.float32)
            
            # L2 정규화
            faiss.normalize_L2(chunk_embeddings)
            
            # FAISS 인덱스 생성
            dimension = chunk_embeddings.shape[1]
            self.faiss_index = faiss.IndexFlatIP(dimension)
            self.faiss_index.add(chunk_embeddings)
            
            print(f"[ChunkRetriever] 인덱스 구축 완료 - {self.faiss_index.ntotal}개 청크")
            
        except Exception as e:
            print(f"[ChunkRetriever] 인덱스 구축 중 오류: {e}")
            traceback.print_exc()
    
    def retrieve_documents(self, query: str) -> List[BaseDocument]:
        """쿼리와 유사한 청크를 찾고 해당 문서 반환"""
        try:
            # 쿼리 임베딩
            query_embedding = self.embedding_model.encode([query])
            query_embedding = query_embedding.astype(np.float32)
            faiss.normalize_L2(query_embedding)
            
            # 검색 수행 (더 많은 청크 검색)
            k = min(self.top_k * 3, self.faiss_index.ntotal)
            scores, indices = self.faiss_index.search(query_embedding, k)
            
            # 문서별로 최고 점수 청크 수집
            doc_scores = {}
            doc_chunks = {}
            
            for score, idx in zip(scores[0], indices[0]):
                if idx == -1 or score < self.threshold:
                    continue
                
                chunk = self.chunks[idx]
                doc_id = chunk['doc_id']
                
                # 문서별 최고 점수 업데이트
                if doc_id not in doc_scores or score > doc_scores[doc_id]:
                    doc_scores[doc_id] = score
                    doc_chunks[doc_id] = chunk
            
            # 결과 정리
            retrieved_docs = []
            for doc_id, score in doc_scores.items():
                doc = self.documents[doc_id]
                chunk = doc_chunks[doc_id]

                doc.retriever_score = float(score)

                doc.metadata['matched_chunk'] = chunk['text'][:100] + '...',
                doc.metadata['chunk_position'] = f"{chunk['start_pos']}-{chunk['end_pos']}"


                retrieved_docs.append(doc)
            
            # 점수 기준 정렬 및 상위 k개 선택
            retrieved_docs.sort(key=lambda x: x.retriever_score, reverse=True)
            retrieved_docs = retrieved_docs[:self.top_k]
            
            print(f"[ChunkRetriever] 검색 결과: {len(retrieved_docs)}개 문서")
            for doc in retrieved_docs:
                print(f"  - {doc.title[:50]}... (유사도: {doc.retriever_score:.3f})")
                print(f"    매칭 청크: {doc.metadata['matched_chunk'][:50]}...")
            
            return retrieved_docs
            
        except Exception as e:
            print(f"[ChunkRetriever] 검색 중 오류: {e}")
            traceback.print_exc()
            return []