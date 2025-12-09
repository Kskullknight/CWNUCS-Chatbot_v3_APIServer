import queue
import asyncio
import json
import traceback

from collections.abc import AsyncGenerator

from app.core.RAG.display_manager.BaseDisplayManager import BaseDisplayManager

class SSEStreamingDisplayManager(BaseDisplayManager):
    def __init__(self):
        self.streaming_queue = queue.Queue()

    def update(self, chunk):
        self.streaming_queue.put(chunk)
    

    async def generate_streaming_response(self, query: str, rag) -> AsyncGenerator[str, None]:
        try:
            # 비동기 태스크로 그래프 실행

            # 비동기 태스크 생성
            task = asyncio.create_task(rag.answer_question_async(query, self))
            
            # 큐에서 청크를 읽어 스트리밍
            while True:
                try:
                    # 비동기적으로 큐 확인
                    await asyncio.sleep(0.01)
                    
                    try:
                        chunk = self.streaming_queue.get_nowait()
                    except queue.Empty:
                        # 태스크가 완료되었는지 확인
                        if task.done():
                            # 남은 청크들을 모두 처리
                            while True:
                                try:
                                    chunk = self.streaming_queue.get_nowait()
                                    if chunk is None:
                                        break
                                    yield f"data: {json.dumps({'content': chunk, 'done': False}, ensure_ascii=False)}\n\n"
                                except queue.Empty:
                                    break
                            break
                        continue
                    
                    if chunk is None:  # 종료 신호
                        break
                    
                    # SSE 형식으로 전송
                    yield f"data: {json.dumps({'content': chunk, 'done': False}, ensure_ascii=False)}\n\n"
                    
                except Exception as e:
                    print(f"스트리밍 중 에러: {e}")
                    continue
            
            # 태스크 완료 대기
            await task
            
            # 완료 신호
            yield f"data: {json.dumps({'content': '', 'done': True}, ensure_ascii=False)}\n\n"
            
        except Exception as e:
            yield f"data: {json.dumps({'error': traceback.format_exc(), 'done': True}, ensure_ascii=False)}\n\n"

