#!/usr/bin/env python3
"""
창원대학교 컴퓨터공학과 뉴스&이슈 게시판 크롤러
Board ID: 2191
특별한 리스트 구조를 가진 게시판용 커스텀 크롤러
"""

import asyncio
import re
from datetime import datetime
from base_crawler import BaseBoardCrawler

class NewsIssueCrawler(BaseBoardCrawler):
    def __init__(self):
        super().__init__(
            board_name="뉴스이슈",
            board_id="2191",
            menu_id="6636"
        )
    
    async def get_post_list(self, page, page_num):
        """뉴스이슈 게시판의 특별한 구조를 위한 커스텀 메서드"""
        try:
            if page_num == 1:
                # 첫 페이지는 직접 URL로 이동
                url = f"{self.base_url}?mi={self.menu_id}&bbsId={self.board_id}"
                await page.goto(url, wait_until='networkidle')
                await asyncio.sleep(3)
            else:
                # 2페이지 이상은 goPaging 함수 사용
                try:
                    await page.evaluate(f'goPaging({page_num})')
                    await page.wait_for_load_state('networkidle')
                    await asyncio.sleep(2)
                except Exception as e:
                    print(f"Error navigating to page {page_num}: {e}")
                    return []
            
            posts = []
            
            # 뉴스이슈 게시판은 ul/li 구조
            try:
                # 게시글 리스트 항목 찾기 - 정확한 선택자 사용
                list_items = await page.query_selector_all('ul li a[href="javascript:void(0)"]')
                
                print(f"Found {len(list_items)} items on page {page_num}")
                
                for item in list_items:
                    try:
                        post_data = await self.parse_news_item(item)
                        if post_data:
                            posts.append(post_data)
                    except Exception as e:
                        print(f"Error parsing item: {e}")
                        continue
            except Exception as e:
                print(f"Error getting list items on page {page_num}: {e}")
                return []
            
            return posts
        except Exception as e:
            print(f"Critical error on page {page_num}: {e}")
            return []
    
    async def parse_news_item(self, item):
        """뉴스이슈 게시글 아이템 파싱"""
        try:
            # onclick 속성에서 게시글 ID 추출
            onclick = await item.get_attribute('onclick')
            ntt_sn = None
            if onclick:
                # nttView('1365407') 형태에서 ID 추출
                ntt_match = re.search(r"nttView\('(\d+)'\)", onclick)
                if ntt_match:
                    ntt_sn = ntt_match.group(1)
            
            # 제목 추출 - dt 또는 term 태그
            title_elem = await item.query_selector('dt, term')
            title = await title_elem.inner_text() if title_elem else ""
            
            # 본문 미리보기 추출 - 첫 번째 dd 또는 definition 태그
            content_elem = await item.query_selector('dd:first-of-type, definition:first-of-type')
            content_preview = await content_elem.inner_text() if content_elem else ""
            
            # 날짜와 작성자 추출 - 마지막 dd 또는 definition 태그
            date_elem = await item.query_selector('dd:last-of-type, definition:last-of-type')
            if date_elem:
                date_text = await date_elem.inner_text()
                # 날짜 패턴: "2024. 3. 15 강**"
                date_match = re.search(r'(\d{4}\.\s*\d{1,2}\.\s*\d{1,2})', date_text)
                author_match = re.search(r'\s([가-힣*]+)$', date_text)
                
                date = date_match.group(1) if date_match else ""
                author = author_match.group(1) if author_match else ""
            else:
                date = ""
                author = ""
            
            if title and ntt_sn:
                return {
                    'post_id': ntt_sn,
                    'number': '',  # 뉴스이슈는 번호가 표시되지 않음
                    'title': title.strip(),
                    'author': author.strip(),
                    'date': date.strip(),
                    'views': '0',  # 조회수도 리스트에서는 표시되지 않음
                    'content_preview': content_preview.strip()[:200] + '...' if len(content_preview) > 200 else content_preview.strip()
                }
        except Exception as e:
            print(f"Error parsing news item: {e}")
            return None
    
    async def get_post_detail(self, page, post_id):
        """뉴스이슈 게시글 상세 내용 가져오기"""
        # 숫자 ID인 경우 기존 방식 사용
        return await super().get_post_detail(page, post_id)

async def main():
    crawler = NewsIssueCrawler()
    await crawler.crawl()  # 전체 페이지 크롤링
    crawler.save_results(subfolder="학과게시판")  # 다른 게시판과 동일한 폴더에 저장

if __name__ == "__main__":
    asyncio.run(main())