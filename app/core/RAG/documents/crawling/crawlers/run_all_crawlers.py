#!/usr/bin/env python3
"""
창원대학교 컴퓨터공학과 전체 크롤러 실행 스크립트
모든 게시판 크롤러를 순차적으로 실행합니다.
"""

import asyncio
import os
import sys
from datetime import datetime

# 크롤러 임포트
from 학부공지사항_크롤러 import UndergraduateNoticeCrawler
from 대학원공지사항_크롤러 import GraduateNoticeCrawler
from 문서양식함_크롤러 import DocumentFormCrawler
from 자유게시판_크롤러 import FreeBoardCrawler
from 뉴스이슈_크롤러 import NewsIssueCrawler
from 취업게시판_크롤러 import JobBoardCrawler
from 봉림소프트웨어대전_크롤러 import BongrimSoftwareCrawler
from 포토앨범_크롤러 import PhotoAlbumCrawler

async def run_crawler(crawler_class, name, max_pages=None):
    """개별 크롤러 실행"""
    print(f"\n{'='*60}")
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {name} 크롤링 시작...")
    print(f"{'='*60}")
    
    try:
        crawler = crawler_class()
        if max_pages:
            await crawler.crawl(max_pages=max_pages)
        else:
            await crawler.crawl()  # 전체 페이지 크롤링
        crawler.save_results()
        print(f"✅ {name} 크롤링 완료!")
        return True
    except Exception as e:
        print(f"❌ {name} 크롤링 실패: {str(e)}")
        return False

async def main():
    """메인 실행 함수"""
    print(f"""
╔═══════════════════════════════════════════════════════════╗
║     창원대학교 컴퓨터공학과 웹사이트 크롤러              ║
║                                                          ║
║     실행 시간: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}                         ║
╚═══════════════════════════════════════════════════════════╝
    """)
    
    # 크롤러 목록 (크롤러 클래스, 이름, 최대 페이지 수)
    # max_pages를 None으로 설정하면 전체 페이지 크롤링
    crawlers = [
        (UndergraduateNoticeCrawler, "학부공지사항", None),
        (GraduateNoticeCrawler, "대학원공지사항", None),
        (DocumentFormCrawler, "문서양식함", None),
        (FreeBoardCrawler, "자유게시판", None),
        (NewsIssueCrawler, "뉴스&이슈", None),
        (JobBoardCrawler, "취업게시판", None),
        (BongrimSoftwareCrawler, "봉림소프트웨어대전", None),
        (PhotoAlbumCrawler, "포토앨범", None),
    ]
    
    # 결과 통계
    total = len(crawlers)
    success = 0
    failed = 0
    
    # 순차적으로 크롤러 실행
    for crawler_class, name, max_pages in crawlers:
        result = await run_crawler(crawler_class, name, max_pages)
        if result:
            success += 1
        else:
            failed += 1
        
        # 다음 크롤러 실행 전 잠시 대기
        await asyncio.sleep(2)
    
    # 최종 결과 출력
    print(f"""
╔═══════════════════════════════════════════════════════════╗
║                    크롤링 완료 보고서                     ║
╠═══════════════════════════════════════════════════════════╣
║  전체: {total:2d}개  |  성공: {success:2d}개  |  실패: {failed:2d}개                ║
║                                                          ║
║  완료 시간: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}                         ║
╚═══════════════════════════════════════════════════════════╝
    """)
    
    if failed > 0:
        print("\n⚠️  일부 크롤러가 실패했습니다. 로그를 확인해주세요.")
    else:
        print("\n✅ 모든 크롤러가 성공적으로 완료되었습니다!")
    
    print("\n📁 수집된 데이터는 ../changwon_cs_data/ 폴더에 저장되었습니다.")

if __name__ == "__main__":
    # Python 버전 확인
    if sys.version_info < (3, 7):
        print("Python 3.7 이상이 필요합니다.")
        sys.exit(1)
    
    # 크롤러 디렉토리에서 실행 확인
    if not os.path.exists("base_crawler.py"):
        print("크롤러 디렉토리에서 실행해주세요.")
        sys.exit(1)
    
    # 비동기 실행
    asyncio.run(main())