"""
Ragas를 사용한 CWNU 챗봇 평가 스크립트

이 스크립트는 생성된 평가 데이터셋을 사용하여 챗봇의 성능을 평가합니다.
"""

import os
import sys
import json
import asyncio
from pathlib import Path
from typing import List, Dict
from datetime import datetime
from ragas.llms import LangchainLLMWrapper
from langchain_openai import ChatOpenAI

# 프로젝트 루트를 Python 경로에 추가
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from dotenv import load_dotenv

# 환경 변수 로드
load_dotenv(os.path.join(project_root, '.env'))


class CWNUChatbotEvaluator:
    """
    CWNU 챗봇 평가기
    """

    def __init__(self,
                 evaluation_dataset_path: str = None,
                 output_dir: str = None):
        """
        초기화

        Args:
            evaluation_dataset_path: 평가 데이터셋 JSON 파일 경로
            output_dir: 평가 결과 저장 디렉토리
        """
        if output_dir is None:
            output_dir = os.path.join(project_root, 'test_set_generator/evaluation_results')

        self.evaluation_dataset_path = evaluation_dataset_path
        self.output_dir = output_dir
        os.makedirs(self.output_dir, exist_ok=True)

        self.evaluation_dataset = []
        self.results = {}

    def load_evaluation_dataset(self, dataset_path: str = None):
        """
        평가 데이터셋 로드

        Args:
            dataset_path: 데이터셋 파일 경로
        """
        if dataset_path is None:
            dataset_path = self.evaluation_dataset_path

        print(f"📄 평가 데이터셋 로드 중: {dataset_path}")

        with open(dataset_path, 'r', encoding='utf-8') as f:
            self.evaluation_dataset = json.load(f)

        print(f"✓ {len(self.evaluation_dataset)}개의 평가 샘플을 로드했습니다.")


    async def collect_streaming_response(self, query: str, base_url: str = "http://localhost:55557") -> Dict:
        """
        API 서버의 SSE 스트리밍 응답을 수집하여 전체 응답으로 조합
        """
        import httpx
        import json

        full_response = ""
        metadata = {}

        async with httpx.AsyncClient(timeout=120.0) as client:
            async with client.stream(
                "POST",
                f"{base_url}/api/v1/chat/chat",
                json={"message": query},
                headers={"Content-Type": "application/json"}
            ) as response:
                async for line in response.aiter_lines():
                    if line.startswith("data: "):
                        try:
                            data = json.loads(line[6:])  # "data: " 제거

                            if data.get("content"):
                                full_response += data["content"]

                            if data.get("done"):
                                metadata = data.get("metadata", {})
                                break

                        except json.JSONDecodeError:
                            continue

        return {
            "query": query,
            "answer": full_response,
            "metadata": metadata
        }


    async def collect_chatbot_responses(self):
        """
        실제 챗봇 시스템을 통해 각 질문에 대한 답변 및 컨텍스트 수집

        이 메서드는 RAGSystem을 사용하여 각 질문에 대한 답변을 생성하고,
        검색된 문서(contexts)를 수집합니다.
        """

        print("\n🤖 챗봇 응답 수집 중...")

        for idx, item in enumerate(self.evaluation_dataset):
            question = item['user_input']
            item['question'] = question
            print(f"\n[{idx + 1}/{len(self.evaluation_dataset)}] 질문: {question}")

            try:
                # 비동기 방식으로 답변 생성
                result = await self.collect_streaming_response(question)
                # 결과 저장
                item['answer'] = result.get('answer', '')
                item['contexts'] = [
                    doc.get('content', '') for doc in result.get('retrieved_docs', [])
                ]
                item['confidence'] = result.get('confidence', 0.0)
                item['metadata'] = result.get('metadata', {})

                print(f"   ✓ 답변 생성 완료 (신뢰도: {item['confidence']})")

            except Exception as e:
                print(f"   ✗ 오류 발생: {e}")
                item['answer'] = ""
                item['contexts'] = []
                item['error'] = str(e)

        print(f"\n✓ 모든 응답 수집 완료")


    def evaluate_with_ragas(self, metrics: List[str] = None, ) -> Dict:
        """
        Ragas를 사용하여 챗봇 성능 평가

        Args:
            metrics: 평가할 메트릭 리스트
                   - faithfulness: 답변이 검색된 컨텍스트에 충실한지
                   - answer_relevancy: 답변이 질문과 관련있는지
                   - context_precision: 검색된 컨텍스트의 정밀도
                   - context_recall: 검색된 컨텍스트의 재현율
                   - answer_similarity: 답변과 정답의 유사도
                   - answer_correctness: 답변의 정확성

        Returns:
            Dict: 평가 결과
        """
        from datasets import Dataset
        from ragas import evaluate
        from ragas.metrics import (
            faithfulness,
            answer_relevancy,
            context_precision,
            context_recall,
            answer_similarity,
            answer_correctness
        )

        print("\n📊 Ragas 평가 실행 중...")

        # 기본 메트릭 설정
        if metrics is None:
            metric_objects = [
                faithfulness,          # 답변의 사실성
                answer_relevancy,      # 답변의 관련성
                context_precision,     # 컨텍스트 정밀도
                context_recall,        # 컨텍스트 재현율
                answer_similarity,     # 답변 유사도
                answer_correctness     # 답변 정확성
            ]
        else:
            # 선택된 메트릭만 사용
            metric_map = {
                'faithfulness': faithfulness,
                'answer_relevancy': answer_relevancy,
                'context_precision': context_precision,
                'context_recall': context_recall,
                'answer_similarity': answer_similarity,
                'answer_correctness': answer_correctness
            }
            metric_objects = [metric_map[m] for m in metrics if m in metric_map]

        # Ragas 평가 형식으로 데이터 변환
        eval_data = {
            'question': [],
            'answer': [],
            'contexts': [],
            'ground_truth': []
        }

        for item in self.evaluation_dataset:
            # ground_truth가 없는 경우 건너뛰기
            if not item.get('reference'):
                print(f"⚠ 건너뜀: '{item['question']}' (정답 없음)")
                continue

            eval_data['question'].append(item['question'])
            eval_data['answer'].append(item.get('answer', ''))
            eval_data['contexts'].append(item.get('contexts', []))
            eval_data['ground_truth'].append(item['reference'])

        if not eval_data['question']:
            print("❌ 평가할 데이터가 없습니다. ground_truth를 추가하세요.")
            return {}

        # Dataset 생성
        dataset = Dataset.from_dict(eval_data)

        print(f"   평가 샘플 수: {len(dataset)}")
        print(f"   평가 메트릭: {[m.name for m in metric_objects]}")

        # 평가 실행
        try:
            llm = LangchainLLMWrapper(ChatOpenAI(model="gpt-4o-mini"), bypass_temperature=True)
            results = evaluate(
                llm=llm,
                dataset=dataset,
                metrics=metric_objects
            )

            print(results)

            self.results = results._repr_dict

            print("\n✅ 평가 완료!")
            print("\n📈 평가 결과:")
            print("-" * 60)
            for metric, score in self.results.items():
                print(f"   {metric}: {score:.4f}")
            print("-" * 60)

            return results

        except Exception as e:
            print(f"❌ 평가 중 오류 발생: {e}")
            return {}

    def save_results(self, filename: str = None):
        """
        평가 결과 저장

        Args:
            filename: 저장할 파일명
        """
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"evaluation_results_{timestamp}.json"

        output_path = os.path.join(self.output_dir, filename)

        # 평가 결과 및 데이터셋 저장
        save_data = {
            'evaluation_metadata': {
                'timestamp': datetime.now().isoformat(),
                'total_samples': len(self.evaluation_dataset),
                'evaluated_samples': len([
                    item for item in self.evaluation_dataset
                    if item.get('ground_truth')
                ])
            },
            'metrics': {k: float(v) for k, v in self.results.items()} if self.results else {},
            'detailed_results': self.evaluation_dataset
        }

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(save_data, f, ensure_ascii=False, indent=2)

        print(f"\n💾 평가 결과 저장 완료: {output_path}")
        return output_path

    def generate_report(self):
        """
        평가 결과 리포트 생성
        """
        print("\n" + "=" * 60)
        print("CWNU 챗봇 평가 리포트")
        print("=" * 60)

        if not self.results:
            print("평가 결과가 없습니다.")
            return

        print(f"\n총 평가 샘플 수: {len(self.evaluation_dataset)}")

        print("\n📊 전체 평가 메트릭:")
        print("-" * 60)
        for metric, score in self.results.items():
            # 점수에 따른 등급 표시
            if score >= 0.8:
                grade = "🟢 우수"
            elif score >= 0.6:
                grade = "🟡 양호"
            elif score >= 0.4:
                grade = "🟠 보통"
            else:
                grade = "🔴 개선필요"

            print(f"{metric:25s}: {score:.4f} {grade}")

        print("-" * 60)

        # 질문 타입별 분석
        print("\n📋 질문 타입별 분석:")
        query_types = {}
        for item in self.evaluation_dataset:
            qtype = item.get('query_type', 'unknown')
            if qtype not in query_types:
                query_types[qtype] = []
            query_types[qtype].append(item)

        for qtype, items in query_types.items():
            print(f"\n   {qtype}: {len(items)}개")
            answered = len([i for i in items if i.get('answer')])
            print(f"   - 답변 생성: {answered}/{len(items)}")

        print("\n" + "=" * 60)


async def main():
    """
    메인 실행 함수
    """
    print("=" * 60)
    print("CWNU 챗봇 평가 시스템")
    print("=" * 60)

    # 평가 데이터셋 경로 확인
    # test_dir = os.path.join(project_root, 'test/evaluation_datasets')
    # template_path = os.path.join(test_dir, 'evaluation_dataset_template.json')
    template_path = "/home/jskim/SCB_v2/APIServer/test/RAGAs/test.json"

    if not os.path.exists(template_path):
        print(f"❌ 평가 데이터셋을 찾을 수 없습니다: {template_path}")
        print("   먼저 generate_evaluation_dataset.py를 실행하세요.")
        return

    # 평가기 초기화
    evaluator = CWNUChatbotEvaluator(evaluation_dataset_path=template_path, output_dir="/home/jskim/SCB_v2/APIServer/test/RAGAs/result")

    # 1. 평가 데이터셋 로드
    print("\n[1단계] 평가 데이터셋 로드")
    print("-" * 60)
    evaluator.load_evaluation_dataset()

    # 2. 챗봇 응답 수집
    print("\n[2단계] 챗봇 응답 수집")
    print("-" * 60)
    await evaluator.collect_chatbot_responses()

    # 중간 결과 저장
    evaluator.save_results(filename="chatbot_responses.json")

    # 3. Ragas 평가
    print("\n[3단계] Ragas 평가")
    print("-" * 60)

    openai_key = os.getenv("OPENAI_API_KEY")
    
    if openai_key:
        try:
            # 평가 실행 (ground_truth가 있는 항목만)
            evaluator.evaluate_with_ragas()

            # 4. 결과 저장
            print("\n[4단계] 평가 결과 저장")
            print("-" * 60)
            evaluator.save_results()

            # 5. 리포트 생성
            print("\n[5단계] 평가 리포트")
            evaluator.generate_report()

        except Exception as e:
            print(f"❌ 평가 중 오류 발생: {e}")
            print("   응답 수집 결과는 저장되었습니다.")
    else:
        print("⚠ OPENAI_API_KEY가 설정되지 않아 Ragas 평가를 건너뜁니다.")
        print("   챗봇 응답 수집 결과만 저장됩니다.")
        evaluator.save_results(filename="chatbot_responses_only.json")

    print("\n" + "=" * 60)
    print("✅ 평가 완료!")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
