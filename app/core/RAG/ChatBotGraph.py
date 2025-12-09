from typing import List, Dict, Any, TypedDict, Annotated
from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages
from langgraph.graph import StateGraph, END
from langchain_core.messages import HumanMessage
import traceback
from pathlib import Path
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer

from app.core.RAG.documents.BaseDocument import BaseDocument
from app.core.RAG.retriever.BaseRetriever import BaseRetriever
from app.core.RAG.reranker.BaseRernker import BaseReranker
from app.core.RAG.display_manager.BaseDisplayManager import BaseDisplayManager

import os

load_dotenv(os.path.join(Path(__file__).parent.parent, '.env'))

os.environ["CUDA_VISIBLE_DEVICES"] = '2'
print(os.environ["CUDA_VISIBLE_DEVICES"])


# 상태 정의
class ChatbotState(TypedDict):
    messages: Annotated[List[BaseMessage], add_messages]
    query: str
    retrieved_docs: List[BaseDocument]
    context: str
    answer: str
    confidence: float
    metadata: Dict[str, Any]
    streaming: bool  # 스트리밍 모드 플래그
    streamingDisplayManager: BaseDisplayManager


class ChatBotGraph:
    def __init__(self,
        embedding_model: str,
        retriver: BaseRetriever,
        reranker: BaseReranker,
        llm_client,
        documents: List[BaseDocument],
        threshold=0.5
    ):
        self.embedding_model = embedding_model
        self.retriver = retriver
        self.reranker = reranker
        self.llm_client = llm_client
        self.documents = documents

        self.threshold = threshold

        self.workflow = self._setup_workflow()
    
    async def start_graph(self, query, streamingDisplayManager):
        """
        그래프를 통해서 응답 쿼리에 대한 응답 생성
        
        :param self: Description
        :param query: 사용자의 입력
        """
        # print(f"[ChatBotGraph] 워크플로우 시작: {query}")
        initial_state = {
            "messages": [HumanMessage(content=query)],
            "query": query,
            "retrieved_docs": [],
            "context": "",
            "answer": "",
            "confidence": 0.0,
            "metadata": {},
            "streamingDisplayManager": streamingDisplayManager
        }
        
        try:
            result = await self.workflow.ainvoke(initial_state)
            print(f"[ChatBotGraph] 워크플로우 완료: {result["answer"]}")

        except Exception as e:
            traceback.print_exc()
            print(f"[ChatBotGraph] 워크플로우 오류: {e}")
            result = initial_state
            result['answer'] = f"처리 중 오류가 발생했습니다: {e}"
        
        return result
        
    
    def _check_retrieval_docs(self, state: ChatbotState) -> str:
        """검색된 문서가 있는지 확인하여 다음 단계를 결정"""
        retrieved_docs = state.get("retrieved_docs", [])
        
        if not retrieved_docs or len(retrieved_docs) == 0:
            return "no_documents_found"
        else:
            return "documents_found"
    
    
    def _setup_workflow(self):
        """LangGraph 워크플로우 설정"""
        workflow = StateGraph(ChatbotState)

        # 노드 추가
        workflow.add_node("query_processing", self._process_query_node)
        workflow.add_node("document_retrieval", self._retrieve_documents_node)
        workflow.add_node("context_preparation", self._prepare_context_node)
        workflow.add_node("reranking", self._reranking_node)
        workflow.add_node("streaming_answer_generation", self._generate_streaming_answer_node)
        workflow.add_node("no_documents_found", self._handle_no_documents)

        # 엣지 추가
        workflow.set_entry_point("query_processing")
        workflow.add_edge("query_processing", "document_retrieval")
        
        workflow.add_conditional_edges(
            source="document_retrieval",
            path=self._check_retrieval_docs,
            path_map={
                "documents_found": "reranking",
                "no_documents_found": "no_documents_found"
            }
        )
        
        workflow.add_edge("reranking", "context_preparation")
        workflow.add_edge("context_preparation", "streaming_answer_generation")        
        
        workflow.add_edge("streaming_answer_generation", END)
        workflow.add_edge("no_documents_found", END)

        return workflow.compile()


    def _handle_no_documents(self, state: ChatbotState) -> ChatbotState:
        """문서를 찾을 수 없을 때 처리"""
        print(f"[ChatBotGraph] 노드 도착: no_documents_found")
        print(f"[ChatBotGraph] 검색 결과 없음")
        state["answer"] = "죄송합니다. 질문과 관련된 공지사항을 찾을 수 없습니다. 다른 키워드로 다시 질문해 주시거나, 창원대학교 홈페이지를 직접 확인해 주세요."
        state["context"] = "관련 문서를 찾을 수 없습니다."
        state["confidence"] = 0.0
        state["metadata"]["no_documents_reason"] = "검색 결과 없음"
        streamingDisplayManager = state["streamingDisplayManager"]

        streamingDisplayManager.update(state["answer"] + "\n")
        
        return state
    
# ========================== Node ==============================================================
    
    def _process_query_node(self, state: ChatbotState) -> ChatbotState:
        """
        쿼리에 전처리
        
        :param self: Description
        :param state: Description
        :type state: ChatbotState
        :return: Description
        :rtype: ChatbotState
        """
        print(f"[ChatBotGraph] 노드 도착: query_processing")
        query = state.get("query", "")
        print(f"[ChatBotGraph] 원본 쿼리: {query}")

        # 쿼리 정리 및 확장
        # processed_query = self._preprocess_query(query)
        # print(f"[ChatBotGraph] 처리된 쿼리: {processed_query}")

        # state["query"] = processed_query
        # state["metadata"] = {"original_query": query, "processed_query": processed_query}

        return state


    def _preprocess_query(self, query) -> str:
        """쿼리 전처리"""
        # 기본 정리
        query = query.strip()

        return query


    def _retrieve_documents_node(self, state: ChatbotState) -> ChatbotState:
        """
            [[context, score, metadata]]
        """
        state['retrieved_docs'] = self.retriver.retrieve_documents(state['query'])
        return state
    

    def _reranking_node(self, state: ChatbotState) -> ChatbotState:
        query = state['query']
        documents = state['retrieved_docs']

        state['retrieved_docs'] = self.reranker.rerank_documents(query, documents)

        return state

    
    def _format_result_to_xml(self, results: list[BaseDocument]):
        print(results[0])

        xml_parts = ['<SearchResults>']
        for idx, document in enumerate(results, 1):
            if document.reranker_score < self.threshold:
                continue
            # 날짜를 최상위 속성으로 배치
            xml_parts.append(f'  <Document rank="{idx}" date="{document.metadata.get("date", "N/A")}">')
            xml_parts.append(f'    <Metadata>')
            xml_parts.append(f'      <Author>{document.metadata.get("author", "N/A")}</Author>')
            xml_parts.append(f'      <Views>{document.metadata.get("views", "0")}</Views>')
            xml_parts.append(f'      <URL>{document.metadata.get("url", "N/A")}</URL>')
            xml_parts.append(f'    </Metadata>')
            xml_parts.append(f'    <Content><![CDATA[{document.content}]]></Content>')
            xml_parts.append(f'  </Document>')
        
        xml_parts.append('</SearchResults>')
        
        return '\n'.join(xml_parts)
    
    
    def _prepare_context_node(self, state: ChatbotState) -> ChatbotState:
        """컨텍스트 준비 노드"""
        print(f"[ChatBotGraph] 노드 도착: context_preparation")
        retrieved_docs = state["retrieved_docs"][:5]

        print(f"[ChatBotGraph] 검색된 문서 수: {len(retrieved_docs)}")

        if not retrieved_docs:
            state["context"] = "관련 문서를 찾을 수 없습니다."
            state["confidence"] = 0.0
            return state
        
        state["context"] = self._format_result_to_xml(retrieved_docs)

        return state


    async def _generate_streaming_answer_node(self, state: ChatbotState) -> ChatbotState:
        """스트리밍 답변 생성 노드"""
        print(f"[ChatBotGraph] 노드 도착: streaming_answer_generation")
        query = state["query"]
        context = state["context"]
        streamingDisplayManager = state["streamingDisplayManager"]
        print(f"[ChatBotGraph] 답변 생성 시작")

        # 향상된 프롬프트 구성
        prompt = f"""You are an AI assistant for the Changwon National University Computer Engineering Department's notice search system.

## Role and Objectives
- Provide accurate and helpful answers to students' questions based on department notice content.
- Use only information from the provided notice documents to answer questions.

## Answering Principles
1. **Accuracy**: Answer based solely on content explicitly stated in the notices.
2. **Time Sensitivity**: Accurately identify the temporal context of questions (academic year, semester, etc.).
   - **When a specific time period IS mentioned in the question**: 
     - Example: "2016년 졸업요건" → Provide information specifically from 2016 notices
     - Use documents from the requested time period regardless of how old they are
   - **When NO specific time period is mentioned in the question**:
     - Default to the most recent/latest information available
     - Base your answer ONLY on recent data (within last 2-3 years)
     - DO NOT mention old data (e.g., from 2016) if it no longer appears in recent notices
     - If information was present in old documents but absent in recent ones, you may briefly note: "Note: This information was previously available but is not found in recent notices"
     - Critical Rule: Prioritize recent notices over significantly older ones
3. **Transparency**: Clearly state when information is unavailable or uncertain.
4. **Usefulness**: Include source information (URL, author, date) in answers to enhance credibility.

## Answer Structure
1. Direct answer to the question
2. Related detailed information (if available)
3. Source information (notice title, author, date, URL)

## Formatting Guidelines
- When presenting data that can be organized in a tabular format (e.g., schedules, deadlines, requirements, comparisons), use markdown tables
- Example of markdown table format:
  | Column 1 | Column 2 | Column 3 |
  |----------|----------|----------|
  | Data 1   | Data 2   | Data 3   |

## Handling Situations with No Available Information
- When no relevant information exists: "I cannot find the relevant information in the provided notices."
- When only partial information is available: Provide available information and clearly state what is missing.

## Language Requirement
**IMPORTANT**: Regardless of the language of this prompt, you MUST provide your answer in Korean (한국어).

<studentQuestion>
{query}
</studentQuestion>

<Department Notices>
{context}
</Department Notices>

Based on the above notices, please answer the student's question. Write your answer in **markdown format** and always include source information. Remember to respond in Korean."""

        try:
            # 스트리밍 LLM API 호출
            full_answer = ""
            async for chunk in self.llm_client.call_llm_stream(
                    prompt=prompt,
            ):
                full_answer += chunk
                streamingDisplayManager.update(chunk)

            print(f"[ChatBotGraph] 답변 생성 완료")

            if full_answer and not full_answer.startswith("LLM 서버"):
                state["answer"] = full_answer
            else:
                state["answer"] = full_answer or "답변을 생성할 수 없습니다."

        except Exception as e:
            state["answer"] = f"답변 생성 중 오류가 발생했습니다: {e}"

        return state
