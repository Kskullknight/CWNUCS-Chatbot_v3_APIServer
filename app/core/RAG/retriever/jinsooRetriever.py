import pickle
import os
from tqdm import tqdm
from typing import List, Tuple


from langchain_community.vectorstores import FAISS
from langchain_teddynote.retrievers import KiwiBM25Retriever

from app.core.RAG.retriever.BaseRetriever import BaseRetriever
from app.core.RAG.documents.BaseDocument import BaseDocument


class jinssooRetriever(BaseRetriever):
    def __init__(self,
            embedding_model,
            documents: List[BaseDocument],
            output_dir: str = None,
            denseRetriever_k: int = 50,
            sparseRetriever_k: int = 50
        ):
        self.embedding_model = embedding_model
        self.documents = documents

        self.output_dir = output_dir

        self.denseRetriever_k = denseRetriever_k
        self.sparseRetriever_k = sparseRetriever_k

        if output_dir is None:
            self.output_dir = os.path.join(os.path.dirname(__file__), 'vectorStore')

        self.output_path = os.path.join(self.output_dir, 'cwnu_vector.pkl')

        if not os.path.exists(self.output_path):
            self._world_embeddings()
        else:
            print("기존의 pkl을 이용하여 임베딩 작업을 스킵합니다.")

        self.denseRetriever, self.sparseRetriever = self.make_retriever()
                     
        
    def get_embeds(self, content: list[Tuple[str, dict]]) -> Tuple[list[str], list[list[float]], list[dict]]:
        """
        문자열 리스트에서 각 문자열에 대한 임베딩 값 생성
        
        :param self: Description
        :param titles_and_content: 제목과 내용이 합쳐진 하나의 문자열들의 리스트 (합친 문자열, 메타 데이터)
        :type content: list[Tuple[str, dict]]
        :return: (임베딩된 원본 문자열 리스트, 문자열에 대한 임베딩 값, 데이터의 메타데이터 리스트)
        :rtype: list[list[str], list[float], list[dict]]
        """
        embeddings = []; original_titles = []; all_meta_data = []

        batch_size = 10
        content_size = len(content)

        
        for idx in tqdm(range(0, content_size, batch_size)):
            print("processing...",idx, content_size)

            start = idx
            end = min(idx + batch_size, content_size)

            # 문자열과 메타 데이터를 분리
            # 토큰 제한 때문에 일정한 길이만 잘라서 임베딩
            content_list = [d[0][:12000] for d in content[start:end]]
            meta_data_list = [d[1] for d in content[start:end]]
            
            try:
                embedding = self.embedding_model.encode(content_list)
            except Exception as e:
                print("Token Length Error, cut 5000 length")
                # 토큰 길이를 넘은 경우 5000자만 잘려서 임베딩 시도
                content_list = [d[:5000] for d in content_list]
                embedding = self.embedding_model.encode(content_list)
            
            original_titles.extend(content_list)
            embeddings.extend(embedding)
            all_meta_data.extend(meta_data_list)
        
        return original_titles, embeddings, all_meta_data
    

    def _world_embeddings(self) -> List:
        """
        BaseDocument리스트에 대한 임베딩 값을 생성하고 pickle로 저장
        
        :param self: Description
        :return: [[원문텍스트, [임베딩벡터], 메타데이터]]
        :rtype: List[List[str, List[float], dict]]
        """

        # 데이터 준비 (제목과 내용 결합)
        titles_and_content = []
        for doc in self.documents:

            combined_text = f"날짜: {doc.metadata.get("date", "N/A")}\n작성자: {doc.metadata.get("author", "N/A")}\n제목: {doc.title}"
            
            # 내용이 있는 경우에만 추가
            if doc.content:
                combined_text += f"\n내용: {doc.content}"
            
            metadata = {
                "origin": doc,
            }

            titles_and_content.append((combined_text, metadata))
        
        # 임베딩 생성
        print(f"\n{len(titles_and_content)}개의 문서에 대한 임베딩을 생성합니다...")
        original_texts, embeddings, metadata_list = self.get_embeds(titles_and_content)
        
        # pickle 파일로 저장할 데이터 준비
        # [[원문텍스트, [임베딩벡터], 메타데이터]] 형태로 저장
        cwnu_pairs = []
        for text, embedding, metadata in zip(original_texts, embeddings, metadata_list):
            cwnu_pairs.append([text, embedding, metadata])
        

        # 저장 디렉토리 생성
        if self.output_dir is None:
            self.output_dir = os.path.join(os.path.dirname(__file__), 'vectorStore')
            os.makedirs(self.output_dir, exist_ok=True)
        
        # pickle 파일 저장
        
        print(f"\n임베딩 저장 중...")
        
        with open(self.output_path, 'wb') as f:
            pickle.dump(cwnu_pairs, f)
        
        print(f"\n✅ 임베딩이 성공적으로 저장되었습니다!")
        print(f"📁 저장 경로: {self.output_path}")
        print(f"📊 저장된 임베딩 수: {len(cwnu_pairs)}")
        
        # 파일 크기 확인
        file_size = os.path.getsize(self.output_path) / (1024 * 1024)  # MB로 변환
        print(f"💾 파일 크기: {file_size:.2f} MB")
        
        return cwnu_pairs


    def make_retriever(self) -> Tuple[FAISS, KiwiBM25Retriever]:
        """
        밀집 검색기와 희소 검색기를 생성하고 반환
        
        :param self: Description
        :return: (밀집 검색기, 희소 검색기)
        :rtype: Tuple[FAISS, KiwiBM25Retriever]
        """
        # 절대경로로 변경 (vectorStore는 retriever 폴더 안에 있음)

        with open(self.output_path, 'rb') as file:
            cwnu_pairs = pickle.load(file)

            """[[원몬문장, [임베딩벡터], 메타데이터]]"""
            s_v_pair = [[d[0], d[1]] for d in cwnu_pairs]
            meta_data = [d[2] for d in cwnu_pairs]

            vector_db_cwnu = FAISS.from_embeddings(s_v_pair, self.embedding_model, metadatas=meta_data)
            
            texts = [d[0] for d in cwnu_pairs]

            bm25_Retriever = KiwiBM25Retriever.from_texts(
                texts,
                metadatas = meta_data
            )

            bm25_Retriever.k = self.sparseRetriever_k

            return vector_db_cwnu, bm25_Retriever


    def parse_search_results(self, dense_results, sparse_results) -> List[BaseDocument]:
        """
        밀집 검색기의 결과와 희소 검색기의 결과 중 중복을 제거하고
        BaseDocument 형식으로 변환하여 하나의 결과 리스로 반환
        
        :param self: Description
        :return: 
        :rtype: List
        """
        parsed_results = []
        
        # 밀집 검색 결과 파싱 (튜플 형식)
        for doc, score in dense_results:
            document = doc.metadata["origin"]

            document.metadata["retriever_type"] = "dense"
            document.retriever_score = score

            parsed_results.append(document)
        
        # 희소 검색 결과 파싱 (딕셔너리 형식)
        for result in sparse_results:

            document = result.metadata["origin"]

            document.metadata["retriever_type"] = "sparse"
            document.retriever_score = result.metadata.get('score', 0)

            parsed_results.append(document)
        
        return parsed_results
    

    def retrieve_documents(self, query: str) -> List[BaseDocument]:
        query_embed = self.embedding_model.encode(query, prompt_name="query")

        denseResult = self.denseRetriever.similarity_search_with_score_by_vector(query_embed, self.denseRetriever_k)
        sparseResult = self.sparseRetriever.search_with_score(query)
        
        # 모든 결과 합치기
        all_results = self.parse_search_results(denseResult, sparseResult)
        print(f"\n전체 결과 개수: {len(all_results)}")
            
        print(f"\nRetieve 완료! 상위 5개 결과:")
        
        for i, result in enumerate(all_results[:5]):
            print(f"\n{i+1}. 점수: {result.retriever_score:.4f}")
            print(f"   메타데이터: {result.metadata}")
            print(f"   내용 미리보기: {result.content[:100]}...")
        
        return all_results
        

if __name__ == "__main__":
    # 임베딩 생성 테스트
    print("임베딩 생성 테스트 시작")
    from sentence_transformers import SentenceTransformer
    from RAG.documents.DataLoader import dataloader

    embedding_model = SentenceTransformer("Qwen/Qwen3-Embedding-8B")
    data = dataloader.documenets
    re = jinssooRetriever(embedding_model, data)
    print(re.tat)
    print("임베딩 생성 테스트 끝")




