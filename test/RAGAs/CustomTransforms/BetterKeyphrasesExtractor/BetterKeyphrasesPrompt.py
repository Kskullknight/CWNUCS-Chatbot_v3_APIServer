import typing as t

from ragas.testset.transforms.extractors.llm_based import (
    TextWithExtractionLimit,
    KeyphrasesExtractorPrompt,
    Keyphrases
)

class BetterKeyphrasesPrompt(KeyphrasesExtractorPrompt):
    instruction: str = (
        """
# Role
Document Relationship Analyst

# Task
Extract a flattened list of keywords from the [School Announcement] to index this document and establish relationships with other documents.

# Extraction Rules
Analyze the text based on Subject, Date, Target, and Purpose, but do not categorize the output. Adhere to the following constraints:
Selection Limit: Extract a maximum of 3 distinct keywords per logical dimension (Subject,Academic Term, Target, Purpose).
Simplification: Convert phrases into standardized nouns (e.g., "Students who need help" → "Financial_Aid").

        """
    )

    examples: t.List[t.Tuple[TextWithExtractionLimit, Keyphrases]] = [
        (
            TextWithExtractionLimit(
                text="2025-2학기 장학사정 반영을 위한 어학성적표 제출바랍니다.\n1. 대상: 2025-1학기 재학생 (수업연한 초과자 제외)\n2. **제출기한: 2025.7.23.(수)**\n3. 최근 2년 이내의 성적만 인정함\n단, 한 번 제출한 회차의 어학성적표는 다시 제출할 수 없음 (성적표 하나 당 1회에 한하여 인정)\n4. 어학성적 인정 대상 시험: TOEIC, Opic, 토익스피킹\n5. 제출방법: 메일 제출 (computer@changwon.ac.kr) 또는 직접 제출\n- 제출 시 파일명: 어학성적증명서_학년_학번_이름 ☞ 학년은 2025-1학기 기준으로 작성\n(예. 어학성적증명서_3학년_20221229_컴공과)",
                max_num=5,
            ),
            Keyphrases(
                keyphrases=[
                    "이수구분변경",
                    "졸업대상자",
                    "졸업사정",
                    "졸업예정자",
                    "2024학년도 후기"
                ]
            ),
        ),
        (
            TextWithExtractionLimit(
                text="제목: ☆2025.8월 졸업예정자☆ 2024학년도 후기('25. 8월) 졸업대상자 이수구분 변경 신청안내\n\n****\n**2024학년도 후기('25. 8월) 졸업대상자 이수구분 변경 안내**\n□ 2024 학년도 후기 (2025.8 월 ) 졸업예정자 이수구분 변경 기간을 아래와 같이 안내하오니 **이수구분 변경이 필요한 학생은**\n**반드시 기한을 준수하여 신청** 해주시기 바랍니다.\n****\n**《졸업 본사정 세부업무 추진 일정표》**\n**□졸업사정 심사 기준**\n[국립 창원대학교 학사운영규정 제 14 장 제 93 조 ( 졸업요건 ), 제 94 조 ( 졸업자격 인정 )]\n1. 교양 및 전공필수 ㆍ 전공선택 등의 이수과목 ㆍ 학점 충족 여부\n2. 최소전공 이수학점의 충족 여부\n3. 복수전공 , 부전공 , 연계전공 , 교직 및 심화전공의 이수과목 ㆍ 학점의 충족 여부\n4. 수료학점 충족 여부\n5. 취득학점의 평점평균 충족 여부\n6. 재학연한의 초과 여부\n7. 졸업논문 등의 합격 여부\n8. 졸업자격인증 이수 여부.\n| 구분 | 업 무 내 용 | 기간 | 비고 |\n| 학생 | 2025-1학기 이수교과목 이수구분 변경《최종 이수과목 이수구분 변경 기간》※ '25-하기 계절수업 이수구분변경은 '25.7.22.부터 가능 | 2025. 7. 9.(수)~ 7. 14.(월) 18시 | -학사정보⇨이수구분변경 신청(학생)⇨승인(학과)※다전공 자격원 제출:이수구분 변경사항 반영 이후자격원 제출 |",
                max_num=5,
            ),
            Keyphrases(
                keyphrases=[
                    "어학성적표제출",
                    "장학사정",
                    "재학생",
                    "어학시험",
                    "어학성적"
                ]
            ),
        )
    ]
