import json
import os
from typing import List, Dict

from app.core.RAG.documents.BaseReader import BaseReader, BaseDocument


class JsonReader(BaseReader):
    """
    창원대학교 공지사항 JSON 데이터를 관리하는 클래스
    """
    
    def __init__(self, json_file: str = './data/cwnu_all_notices_parallel.json'):
        """
        NoticeManager 초기화
        
        Args:
            json_file (str): JSON 파일명
        """
        self.json_file = json_file
        self.origin_data: List[Dict] = []
        self.notices = []
        self._load_document()
    
    
    def _load_document(self) -> bool:
        """
        JSON 파일에서 공지사항 데이터를 로드
        
        Returns:
            bool: 로드 성공 여부
        """
        current_dir = os.path.dirname(os.path.abspath(__file__))
        full_path = os.path.join(current_dir, self.json_file)
        
        try:
            with open(full_path, 'r', encoding='utf-8') as f:
                self.origin_data = json.load(f)
                
            for data in self.origin_data:
                metadata = {
                    'url': data['url'],
                    'content_type': data['content_type'],
                    'author': data['author'],
                    'date': data['date'],
                    'view_count': int(data['views']),
                }

                document = BaseDocument(
                    id=data["ntt_sn"],
                    title=data['title'],
                    content=data['content'],
                    metadata=metadata
                )
                
                self.notices.append(document)                
                
            print(f"✓ {len(self.notices)}개의 공지사항을 성공적으로 로드했습니다.")
            
            return True
        except Exception as e:
            print(f"✗ 파일 로드 실패: {e}")
            return False
    
    
    def get_all_document(self) -> List[BaseDocument]:
        """
        모든 공지사항 반환
        
        Returns:
            List[Dict]: 전체 공지사항 배열
        """
        return self.notices
    
    
    def get_statistics(self):
        """
        공지사항 통계 정보 반환
        
        Returns:
            Dict: 통계 정보
        """
        if not self.notices:
            return {}
        
        total_views = sum(
            int(notice.get('views', '0').replace(',', '')) 
            for notice in self.notices
        )
        
        content_type_stats = {}
        for notice in self.notices:
            ct = notice.get('content_type', 'unknown')
            content_type_stats[ct] = content_type_stats.get(ct, 0) + 1
        
        return {
            'total_notices': len(self.notices),
            'total_views': total_views,
            'average_views': total_views // len(self.notices) if self.notices else 0,
            'content_type_distribution': content_type_stats
        }

# 사용 예시
if __name__ == "__main__":
    # NoticeManager 인스턴스 생성
    nm = JsonReader()
    
    # 전체 공지사항 개수
    print(f"\n전체 공지사항 수: {len(nm.get_all_notices())}개")
    
    # 통계 정보
    print("\n통계 정보:")
    stats = nm.get_statistics()
    print(f"- 전체 공지사항: {stats['total_notices']}개")
    print(f"- 총 조회수: {stats['total_views']:,}회")
    print(f"- 평균 조회수: {stats['average_views']:,}회")
    print(f"- 컨텐츠 타입 분포: {stats['content_type_distribution']}")