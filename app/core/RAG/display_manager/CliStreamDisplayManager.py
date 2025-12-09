import queue
import asyncio
import json

from collections.abc import AsyncGenerator

from app.core.RAG.display_manager.BaseDisplayManager import BaseDisplayManager

class CliStreamingDisplayManager(BaseDisplayManager):
    def __init__(self):
        self.streaming_queue = queue.Queue()
        self.content = ""  # content 초기화

    def update(self, chunk):
        """LLM이 chunk를 보낼 때 호출됨"""
        self.content += chunk
        self.streaming_queue.put(chunk)
    

    async def generate_streaming_response(self, query: str, rag) -> AsyncGenerator[str, None]:
        """
        CLI에서 출력하는 스트리밍 버전.
        더 이상 SSE를 사용하지 않고 터미널에 직접 print함.
        """
        try:
            # 비동기 태스크로 그래프 실행
            task = asyncio.create_task(
                rag.answer_question_async(query, self)
            )
            while True:
                try:
                    await asyncio.sleep(0.01)

                    try:
                        chunk = self.streaming_queue.get_nowait()
                    except queue.Empty:
                        if task.done():
                            # 남은 청크 모두 출력
                            while True:
                                try:
                                    chunk = self.streaming_queue.get_nowait()
                                    if chunk is None:
                                        break
                                    print(chunk, end="", flush=True)
                                except queue.Empty:
                                    break
                            break
                        continue

                    if chunk is None:  # 종료 신호
                        break

                    # CLI로 스트리밍 출력
                    print(chunk, end="", flush=True)

                except Exception as e:
                    print(f"\n[Streaming Error] {e}")
                    continue

            # 태스크 완료 대기
            result = await task

            # CLI용 완료 메시지
            metadata = result.get("metadata", {})
            print("\n\n=== [응답 생성 완료] ===")
            print(json.dumps(metadata, ensure_ascii=False, indent=2))

        except Exception as e:
            print(f"\n[Error] {e}")


