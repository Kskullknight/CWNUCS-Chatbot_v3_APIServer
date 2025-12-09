import os
import sys
import asyncio
from typing import Dict, Any
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer

from app.core.RAG.ChatBotGraph import ChatBotGraph
from app.core.RAG.documents.DataLoader import dataloader
from app.core.RAG.retriever.jinsooRetriever import jinssooRetriever
from app.core.RAG.retriever.CHumkRetriever import ChunkRetriever
from app.core.RAG.llm_client.LLMClient import LLMAPIClient
from app.core.RAG.reranker.FlagRerankerWapper import FlagRerankerWapper



# 프로젝트 루트에서 .env 파일 로드
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), '.env'))
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ["CUDA_VISIBLE_DEVICES"] = os.getenv("API_GPU_DEVICES", "0")


class AdvancedSchoolNoticeRAG:
    def __init__(self, llm_url, embedding_model="Qwen/Qwen3-Embedding-8B"):
        """
        고급 RAG 시스템 초기화 (스트리밍 지원)

        Args:
            data_file_path: 공지사항 데이터 파일 경로
            model_name: 임베딩 모델 이름
        """        
        self.embedding = SentenceTransformer(embedding_model)
        
        self.documents = dataloader.documenets
        self.retriver = jinssooRetriever(self.embedding, self.documents)
        self.reranker = FlagRerankerWapper()
        self.llm_client = LLMAPIClient(llm_url)

        # LangGraph 워크플로우 초기화
        self.graph = ChatBotGraph(self.embedding, self.retriver, self.reranker, self.llm_client, self.documents)      
        
          
    async def answer_question_async(self, query: str, streamingDisplayManager) -> Dict[str, Any]:

        # 워크플로우 실행
        result = await self.graph.start_graph(query, streamingDisplayManager)

        return {
            "answer": result["answer"],
            "retrieved_documents": result["retrieved_docs"],
            "confidence": result["confidence"],
            "metadata": result["metadata"]
        }

async def main():   
    from APIServer.app.core.RAG.display_manager.CliStreamDisplayManager import CliStreamingDisplayManager
    rag = AdvancedSchoolNoticeRAG("http://localhost:55556")
    streaming_display_manager = CliStreamingDisplayManager(rag)
    
    print("start graph")
    await streaming_display_manager.generate_streaming_response("장학금"),

if __name__ == "__main__":
    import asyncio

    asyncio.run(main())