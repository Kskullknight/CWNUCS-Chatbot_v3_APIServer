from typing import List
import re
from collections import Counter
import math
import faiss
import numpy as np
import traceback

class hybrid_document_retriver():
    
    def __init__(self, documents, embedding_model, faiss_index, threshold, documents_len=5):
        self.faiss_index = faiss_index
        self.embedding_model = embedding_model
        self.documents = documents
        self.threshold = threshold
        self.documents_len = documents_len
        
        # BM25 관련 파라미터
        self.k1 = 1.2  # 용어 빈도 포화 파라미터
        self.b = 0.75  # 길이 정규화 파라미터
        self.epsilon = 0.25  # IDF 하한값
        
        self._preprocess_documents_for_bm25()


    def _preprocess_documents_for_bm25(self):
        """BM25를 위한 문서 전처리"""
        self.doc_tokens = []
        self.doc_lengths = []
        self.term_frequencies = []
        
        for doc in self.documents:
            # 제목과 내용을 합쳐서 토큰화
            doc_text = (doc['title'] + ' ' + doc['full_text']).lower()
            tokens = re.findall(r'\b\w+\b', doc_text)
            
            self.doc_tokens.append(tokens)
            self.doc_lengths.append(len(tokens))
            
            # 용어 빈도 계산
            tf = Counter(tokens)
            self.term_frequencies.append(tf)
        
        # 평균 문서 길이 계산
        self.avg_doc_length = sum(self.doc_lengths) / len(self.doc_lengths) if self.doc_lengths else 0
        
        # 문서 빈도 계산 (각 용어가 나타나는 문서 수)
        self.doc_frequencies = Counter()
        for tf in self.term_frequencies:
            for term in tf.keys():
                self.doc_frequencies[term] += 1
        
        # 총 문서 수
        self.total_docs = len(self.documents)


    def _calculate_bm25_score(self, query_tokens: List[str], doc_idx: int) -> float:
        """BM25 점수 계산"""
        doc_tf = self.term_frequencies[doc_idx]
        doc_length = self.doc_lengths[doc_idx]
        
        score = 0.0
        
        for term in query_tokens:
            if term in doc_tf:
                # 용어 빈도 (TF)
                tf = doc_tf[term]
                
                # 문서 빈도 (DF)
                df = self.doc_frequencies[term]
                
                # IDF 계산
                idf = math.log((self.total_docs - df + 0.5) / (df + 0.5))
                
                # IDF 하한값 적용
                if idf < self.epsilon:
                    idf = self.epsilon
                
                # BM25 점수 계산
                numerator = tf * (self.k1 + 1)
                denominator = tf + self.k1 * (1 - self.b + self.b * (doc_length / self.avg_doc_length))
                
                score += idf * (numerator / denominator)
        
        return score


    def _bm25_search(self, query: str, top_k: int = 50) -> List[tuple]:
        """BM25를 사용한 문서 검색"""
        query_tokens = re.findall(r'\b\w+\b', query)
        
        if not query_tokens:
            return [(idx, 0.0) for idx in range(len(self.documents))]
        
        # 각 문서에 대해 BM25 점수 계산
        scores = []
        for doc_idx in range(len(self.documents)):
            score = self._calculate_bm25_score(query_tokens, doc_idx)
            scores.append((doc_idx, score))
        
        # 점수 기준 정렬
        scores.sort(key=lambda x: x[1], reverse=True)
        
        # 상위 k개 반환 (점수가 0보다 큰 것만)
        # return [(idx, score) for idx, score in scores[:top_k] if score > 0]
        return [(idx, score) for idx, score in scores[:top_k]]


    def _keyword_search(self, query: str) -> List[int]:
        """BM25 기반 키워드 검색으로 문서 후보 필터링"""
        bm25_results = self._bm25_search(query, top_k=50)
        
        if not bm25_results:
            return list(range(len(self.documents)))
        
        candidate_indices = [idx for idx, score in bm25_results]
        
        print(f"[ChatBotGraph] BM25 검색 결과: {len(candidate_indices)}개 문서")
        for idx, score in bm25_results[:5]:  # 상위 5개만 출력
            print(f"[ChatBotGraph] 문서 {idx}: {self.documents[idx]['title'][:50]}... (BM25 점수: {score:.3f})")
        
        return candidate_indices


    def retrieve_documents(self, query) -> List:
        """하이브리드 문서 검색 노드 (키워드 + 벡터 검색)"""

        try:
            # 1단계: 키워드 기반 검색으로 후보 문서 필터링
            keyword_candidates = self._keyword_search(query)
            
            # 키워드 필터링 결과가 너무 많으면 상위 N개만 사용
            if len(keyword_candidates) > 50:
                keyword_candidates = keyword_candidates[:50]
            
            # 2단계: 필터링된 문서들에 대해서만 벡터 검색 수행
            if not keyword_candidates:
                return []
            
            # 쿼리 임베딩 생성
            query_embedding = self.embedding_model.encode([query])
            faiss.normalize_L2(query_embedding)

            # 후보 문서들의 임베딩을 추출하여 임시 인덱스 생성
            candidate_embeddings = []
            candidate_docs = []
            
            for idx in keyword_candidates:
                if idx < len(self.documents):
                    candidate_docs.append(self.documents[idx])
                    # 문서 임베딩을 FAISS 인덱스에서 추출
                    doc_embedding = self.faiss_index.reconstruct(idx)
                    candidate_embeddings.append(doc_embedding)
            
            if not candidate_embeddings:
                return []
            
            # 임시 FAISS 인덱스 생성
            candidate_embeddings = np.array(candidate_embeddings).astype(np.float32)
            temp_index = faiss.IndexFlatIP(candidate_embeddings.shape[1])
            temp_index.add(candidate_embeddings)
            
            # 벡터 검색 수행
            k = min(10, temp_index.ntotal)
            scores, indices = temp_index.search(query_embedding.astype(np.float32), k)

            # 검색 결과 정리
            retrieved_docs = []
            seen_doc_ids = set()
            result = []
            

            for score, temp_idx in zip(scores[0], indices[0]):
                if temp_idx == -1 or temp_idx >= len(candidate_docs):
                    continue

                candidate_doc = candidate_docs[temp_idx]
                doc_id = candidate_doc['doc_id']

                # 중복 문서 제거 (최고 점수만 유지)
                if doc_id not in seen_doc_ids and doc_id < len(self.documents):
                    original_doc = self.documents[doc_id]

                    retrieved_doc = {
                        'doc_id': doc_id,
                        'title': original_doc['title'],
                        'content': original_doc['full_text'],
                        'metadata': original_doc['metadata'],
                        'similarity_score': float(score)
                    }

                    if retrieved_doc['similarity_score'] < self.threshold:
                        continue
                    retrieved_docs.append(retrieved_doc)
                    seen_doc_ids.add(doc_id)

            # 점수 기준 정렬 및 상위 문서 선택
            retrieved_docs.sort(key=lambda x: x['similarity_score'], reverse=True)
            result = retrieved_docs[:self.documents_len]  # 상위 5개 문서
            
            print(f"[ChatBotGraph] 키워드 검색 후보: {len(keyword_candidates)}개, 최종 선택: {len(retrieved_docs)}개")
            for doc in retrieved_docs:
                print(f"[ChatBotGraph] 문서 ID: {doc['doc_id']}, 제목: {doc['title']}, 유사도: {doc['similarity_score']:.3f}")

        except Exception as e:
            traceback.print_exc()
            print(f"[ChatBotGraph] 하이브리드 검색 중 에러 발생: {e}")
            result = []

        return result
    