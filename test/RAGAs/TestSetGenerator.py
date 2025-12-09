import os
import pandas as pd
from typing import List

import sys
from pathlib import Path

# 프로젝트 루트를 sys.path에 추가
sys.path.append(str(Path(__file__).parent.parent.parent))

import openai
from langchain_core.documents import Document
from langchain_openai import ChatOpenAI
import datetime

from ragas.llms import LangchainLLMWrapper
from ragas.embeddings import OpenAIEmbeddings
from ragas.testset.graph import KnowledgeGraph, Node, NodeType
from ragas.testset.persona import Persona
from ragas.testset.transforms import apply_transforms
from ragas.testset.transforms import OverlapScoreBuilder
from ragas.testset.synthesizers.prompts import ThemesPersonasInput
from ragas.testset.synthesizers.multi_hop import MultiHopSpecificQuerySynthesizer
from ragas.testset import TestsetGenerator
from ragas.testset.synthesizers.single_hop.specific import (
    SingleHopSpecificQuerySynthesizer,
)


from CustomTransforms.BetterKeyphrasesExtractor.BetterKeyphrasesExtractor import BetterKeyphrasesExtractor

from app.core.RAG.documents.DataLoader import dataloader


class CWNUCBTestsetGenerator:
    def __init__(
            self,
            llm_model: str = "gpt-4o-mini",
            critic_llm: str = "gpt-4o",
            embedding_model: str = "text-embedding-3-small",
            saved_kg: str = None,
        ):

        
        os.environ["OPENAI_API_KEY"] = self.openai_api_key

        self.llm_model = llm_model
        self.embedding_model = embedding_model
        self.critic_llm = critic_llm
        self.saved_kg = saved_kg

        # 저장된 KnowledgeGraph 파일이 있으면 로드, 없으면 새로 생성
        if saved_kg and os.path.exists(saved_kg):
            print(f"📂 저장된 KnowledgeGraph 로드 중: {saved_kg}")
            self.kg = KnowledgeGraph.load(saved_kg)
            self.kg_loaded_from_file = True
            print(f"✓ KnowledgeGraph 로드 완료 (노드 수: {len(self.kg.nodes)})")
        else:
            self.kg = KnowledgeGraph()
            self.kg_loaded_from_file = False

        self.results = None

        self._init_ragas_componenets()
    

    def _init_ragas_componenets(self):
        self.llm = LangchainLLMWrapper(ChatOpenAI(model=self.llm_model), bypass_temperature=True)
        self.critic_llm=ChatOpenAI(model=self.critic_llm),
        self.openai_client = openai.AsyncOpenAI()
        self.embedding = OpenAIEmbeddings(
            client=self.openai_client,
            model=self.embedding_model
        )
    

    def load_cwnu_documents(self, max_docs: int = None) -> List:
        """
        CWNU 공지사항 데이터 로드

        Args:
            max_docs: 최대 문서 수 (None이면 전체 로드)

        Returns:
            로드된 문서 리스트
        """


        print("\n📚 CWNU 공지사항 데이터 로드 중...")

        # JsonReader를 통해 데이터 로드
        self.documents = dataloader.documenets

        if max_docs:
            self.documents = self.documents[:max_docs]

        print(f"✓ {len(self.documents)}개의 공지사항 로드 완료")
        return self.documents


    def build_knowledag_graph(self) -> KnowledgeGraph:
        # 파일에서 로드된 경우 건너뛰기
        if self.kg_loaded_from_file:
            print("✓ 저장된 KnowledgeGraph를 사용합니다. 빌드를 건너뜁니다.")
            return self.kg

        if self.documents is None:
            self.load_cwnu_documents()

        for doc in self.documents:
            node = Node(
                type=NodeType.DOCUMENT,
                properties={
                    "page_content": f"제목: {doc.title}\n\n{doc.content}",
                    "document_metadata": doc.metadata,
                }
            )
            self.kg.nodes.append(node)

        print(f"✓ {len(self.kg.nodes)}개의 노드 생성 완료")
        return self.kg


    async def apply_transforms(self):

        if self.kg is None:
            self.build_knowledge_graph()
        
        if self.kg_loaded_from_file:
            return
        

        better_keyphrases_extractor = BetterKeyphrasesExtractor(
            llm=self.llm,
            property_name="keyphrases", 
            max_num=10,
        )

        overlap_score_builder = OverlapScoreBuilder(
            property_name="keyphrases",
            new_property_name="overlap_score",
            threshold=0.01,
            distance_threshold=0.9,
        )

        transforms = [
            better_keyphrases_extractor,
            overlap_score_builder
        ]
        for transform in transforms:
            if hasattr(transform, "adapt_prompts"):
                prompts = await transform.adapt_prompts("korean", llm=self.llm)
                transform.set_prompts(**prompts)
        
        apply_transforms(self.kg, transforms=transforms)

        self.kg.save(f"./kg_{datetime.date.today().strftime('%Y%m%d')}.json")


    def setup_personas(self):
        self.personas = [
            Persona(
                name="신입생",
                role_description="창원대학교 컴퓨터공학과에 갓 입학한 학생으로, "
                                "학교 생활과 학과 정보에 대해 궁금한 것이 많습니다. "
                                "수강신청, 장학금, 학사일정 등 기본적인 정보를 찾고 있습니다."
            ),
            Persona(
                name="재학생",
                role_description="컴퓨터공학과 2~3학년 재학생으로, "
                                "전공 수업, 프로젝트, 대회, 인턴십 기회에 관심이 있습니다. "
                                "취업 준비와 관련된 정보도 찾고 있습니다."
            ),
            Persona(
                name="졸업예정자",
                role_description="곧 졸업을 앞둔 4학년 학생으로, "
                                "졸업 요건, 취업 정보, 대학원 진학 관련 공지를 주로 확인합니다. "
                                "채용 공고나 기업 설명회 정보에 특히 관심이 많습니다."
            ),
            Persona(
                name="대학원생",
                role_description="컴퓨터공학과 대학원에 재학 중인 학생으로, "
                                "연구 관련 공지, 학술 행사, 논문 발표 기회에 관심이 있습니다. "
                                "장학금 및 연구비 지원 정보를 찾고 있습니다."
            ),
        ]


    def generate_testset(self, testset_size: int = 50) -> pd.DataFrame:
        """
        테스트셋 생성

        Args:
            testset_size: 생성할 테스트 케이스 수

        Returns:
            생성된 테스트셋 DataFrame
        """


        if self.kg is None:
            raise ValueError("Knowledge Graph가 구축되지 않았습니다. "
                           "apply_transforms()를 먼저 실행하세요.")

        if self.personas is None:
            self.setup_personas()

        print(f"\n🚀 테스트셋 생성 시작")
        print(f"  - 목표 테스트 케이스 수: {testset_size}")
        print(f"  - 사용 페르소나 수: {len(self.personas)}")

        self.query_distibution = [
            (
                SingleHopSpecificQuerySynthesizer(llm=self.llm, property_name="keyphrases"),
                # 1.0,
                0.5,
            ),
            (
                MultiHopSpecificQuerySynthesizer(
                    llm=self.llm,
                    relation_overlap_property="overlapped_items",
                    property_name="keyphrases",
                    relation_type="keyphrases_overlap"
                ),
                0.5,
            ),
        ]

        # TestsetGenerator 초기화
        generator = TestsetGenerator(
            knowledge_graph=self.kg,
            persona_list=self.personas,
            llm=self.llm,
            embedding_model=self.embedding_model
        )

        # 테스트셋 생성
        print("\n⏳ 테스트셋 생성 중... (시간이 소요될 수 있습니다)")

        testset = generator.generate(
            testset_size=testset_size,
            query_distribution=self.query_distibution
        )

        # DataFrame으로 변환
        testset_df = testset.to_pandas()

        print(f"\n✅ 테스트셋 생성 완료!")
        print(f"  - 생성된 테스트 케이스 수: {len(testset_df)}")
        print(f"  - 컬럼: {list(testset_df.columns)}")

        return testset_df


    def save_testset(
        self,
        testset_df: pd.DataFrame,
        output_path: str = None,
        format: str = "both"
    ):
        """
        테스트셋을 파일로 저장

        Args:
            testset_df: 저장할 테스트셋 DataFrame
            output_path: 저장 경로 (None이면 기본 경로 사용)
            format: 저장 형식 ("csv", "json", "both")
        """
        if output_path is None:
            output_path = Path(__file__).parent.parent / "test" / "ragas_testset"
        else:
            output_path = Path(output_path)

        output_path.parent.mkdir(parents=True, exist_ok=True)

        # CSV 저장
        if format in ["csv", "both"]:
            csv_path = output_path.with_suffix('.csv')
            testset_df.to_csv(csv_path, index=False, encoding='utf-8-sig')
            print(f"✓ CSV 저장: {csv_path}")

        # JSON 저장
        if format in ["json", "both"]:
            json_path = output_path.with_suffix('.json')
            testset_df.to_json(
                json_path,
                orient='records',
                force_ascii=False,
                indent=2
            )
            print(f"✓ JSON 저장: {json_path}")

        return output_path


    def preview_testset(self, testset_df: pd.DataFrame, num_samples: int = 3):
        """테스트셋 미리보기"""
        print(f"\n📋 테스트셋 샘플 ({num_samples}개):")
        print("=" * 80)

        for idx, row in testset_df.head(num_samples).iterrows():
            print(f"\n[샘플 {idx + 1}]")
            print(f"질문 (Question): {row.get('user_input', 'N/A')}")
            print(f"참고문서 (Document): {row.get('reference_contexts', 'N/A')}")
            print(f"답변 (Answer): {row.get('reference', 'N/A')}")
            


async def main():
    """메인 실행 함수"""

    print("=" * 80)
    print("RAGAS 합성 테스트 데이터셋 생성기")
    print("ChatBotGraph 평가용")
    print("=" * 80)

    # OpenAI API 키 확인
    
    if not api_key:
        print("\n⚠️  경고: OPENAI_API_KEY 환경변수가 설정되지 않았습니다.")
        print("RAGAS는 OpenAI API를 사용하여 합성 데이터를 생성합니다.")
        print("\n.env 파일에 다음을 추가하세요:")
        print("OPENAI_API_KEY=your-api-key-here")
        return

    try:
        # 테스트셋 생성기 초기화
        generator = CWNUCBTestsetGenerator(
            llm_model="gpt-5-mini",  # 비용 효율적인 모델
            critic_llm="gpt-4o",           # 품질 평가는 더 강력한 모델
            embedding_model="text-embedding-3-small",
            
        )

        # CWNU 문서 로드
        generator.load_cwnu_documents()

        generator.build_knowledag_graph()
        generator.setup_personas()
        await generator.apply_transforms()

        testset_df = generator.generate_testset(
            testset_size=50,
        )
        
        # 미리보기
        generator.preview_testset(testset_df, num_samples=3)

        # 저장
        output_path = generator.save_testset(
            testset_df,
            output_path="/home/jskim/SCB_v2/APIServer/test/RAGAs/test",
            format="both"  # CSV와 JSON 모두 저장

        )

        print(f"\n✅ 테스트셋 생성 완료!")
        print(f"💾 저장 위치: {output_path.parent}")

        # 추가 통계
        print(f"\n📈 진화 유형별 분포:")
        if 'evolution_type' in testset_df.columns:
            print(testset_df['evolution_type'].value_counts())

    except Exception as e:
        print(f"\n❌ 오류 발생: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
