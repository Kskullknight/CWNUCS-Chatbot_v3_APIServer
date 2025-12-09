#!/usr/bin/env python3
"""
창원대학교 컴퓨터공학과 게시판 크롤러 베이스 클래스
모든 게시판 크롤러가 상속받아 사용
"""

import asyncio
import json
from datetime import datetime
from playwright.async_api import async_playwright
import re
import os
from abc import ABC, abstractmethod

class BaseBoardCrawler(ABC):
    """게시판 크롤러 베이스 클래스"""
    
    def __init__(self, board_name, board_id, menu_id):
        self.board_name = board_name
        self.board_id = board_id
        self.menu_id = menu_id
        self.base_url = "https://www.changwon.ac.kr/ce/na/ntt/selectNttList.do"
        self.results = {
            "board_info": {
                "name": board_name,
                "board_id": board_id,
                "total_posts": 0,
                "crawled_date": datetime.now().isoformat()
            },
            "posts": []
        }
    
    async def get_total_pages(self, page):
        """전체 페이지 수 확인"""
        try:
            # 페이지네이션 요소 찾기
            pagination = await page.query_selector('.pagination')
            if pagination:
                # 마지막 페이지 번호 찾기
                last_page_links = await page.query_selector_all('.pagination a')
                max_page = 1
                
                for link in last_page_links:
                    onclick = await link.get_attribute('onclick')
                    if onclick and 'goPaging' in onclick:
                        match = re.search(r'goPaging\((\d+)\)', onclick)
                        if match:
                            page_num = int(match.group(1))
                            max_page = max(max_page, page_num)
                
                # 총 페이지 수 정보에서도 확인
                page_info = await page.query_selector('.page_info')
                if page_info:
                    text = await page_info.inner_text()
                    # "전체 2,913 건 1 /195페이지" 형식에서 추출
                    match = re.search(r'/(\d+)페이지', text)
                    if match:
                        return int(match.group(1))
                
                return max_page
            
            # 페이지네이션이 없으면 1페이지만 있는 것
            return 1
        except Exception as e:
            print(f"Error getting total pages: {e}")
            return 1
    
    async def get_post_list(self, page, page_num):
        """특정 페이지의 게시글 목록 가져오기"""
        try:
            if page_num == 1:
                # 첫 페이지는 직접 URL로 이동
                url = f"{self.base_url}?mi={self.menu_id}&bbsId={self.board_id}"
                await page.goto(url, wait_until='networkidle')
                await asyncio.sleep(3)  # 첫 페이지는 3초 대기
            else:
                # 2페이지 이상은 goPaging 함수 사용
                try:
                    await page.evaluate(f'goPaging({page_num})')
                    await page.wait_for_load_state('networkidle')
                    # 페이지 이동 후 충분한 대기
                    await asyncio.sleep(2)  # 2초로 증가
                except Exception as e:
                    print(f"Error navigating to page {page_num}: {e}")
                    # 실패 시 페이지를 다시 로드하고 재시도
                    try:
                        url = f"{self.base_url}?mi={self.menu_id}&bbsId={self.board_id}"
                        await page.goto(url, wait_until='networkidle')
                        await asyncio.sleep(3)  # 페이지 로드 대기
                        
                        # 다시 goPaging 시도
                        await page.evaluate(f'goPaging({page_num})')
                        await page.wait_for_load_state('networkidle')
                        await asyncio.sleep(2)  # 충분한 대기
                    except Exception as retry_e:
                        print(f"Failed to navigate to page {page_num} even after retry: {retry_e}")
                        return []  # 빈 리스트 반환
            
            posts = []
            # 게시글 테이블 찾기
            try:
                rows = await page.query_selector_all('table#nttTable tbody tr, table tbody tr')
                
                for row in rows:
                    try:
                        post_data = await self.parse_post_row(row)
                        if post_data:
                            posts.append(post_data)
                    except Exception as e:
                        print(f"Error parsing row: {e}")
                        continue
            except Exception as e:
                print(f"Error getting rows on page {page_num}: {e}")
                return []
            
            return posts
        except Exception as e:
            print(f"Critical error on page {page_num}: {e}")
            return []
    
    async def parse_post_row(self, row):
        """게시글 목록의 한 행 파싱 (기본 구현)"""
        # 번호
        num_elem = await row.query_selector('td:nth-child(1)')
        post_num = await num_elem.inner_text() if num_elem else ""
        
        # 공지사항인 경우 스킵
        if post_num == "공지":
            return None
        
        # 제목과 링크 - 다양한 선택자 시도
        title_elem = await row.query_selector('td.ta_l.bbs_tit a, td.tit a')
        if title_elem:
            title = await title_elem.inner_text()
            
            # nttSn 추출 - onclick 또는 data-id에서
            ntt_sn = None
            
            # 먼저 data-id 속성 확인
            data_id = await title_elem.get_attribute('data-id')
            if data_id:
                ntt_sn = data_id
            else:
                # onclick 속성 확인
                onclick = await title_elem.get_attribute('onclick')
                if onclick:
                    ntt_match = re.search(r'nttSn=(\d+)', onclick)
                    if ntt_match:
                        ntt_sn = ntt_match.group(1)
            
            # 작성자
            author_elem = await row.query_selector('td:nth-child(3)')
            author = await author_elem.inner_text() if author_elem else ""
            
            # 작성일
            date_elem = await row.query_selector('td:nth-child(4)')
            date = await date_elem.inner_text() if date_elem else ""
            
            # 조회수
            views_elem = await row.query_selector('td:nth-child(5)')
            views = await views_elem.inner_text() if views_elem else "0"
            
            if ntt_sn:
                return {
                    'post_id': ntt_sn,
                    'number': post_num,
                    'title': title.strip(),
                    'author': author.strip(),
                    'date': date.strip(),
                    'views': views.strip()
                }
        
        return None
    
    async def get_post_detail(self, page, post_id):
        """게시글 상세 내용 가져오기"""
        url = f"https://www.changwon.ac.kr/ce/na/ntt/selectNttInfo.do?nttSn={post_id}&mi={self.menu_id}"
        try:
            await page.goto(url, wait_until='networkidle', timeout=15000)  # 15초 타임아웃
        except Exception as timeout_e:
            print(f"Timeout loading post {post_id}, retrying with domcontentloaded...")
            try:
                await page.goto(url, wait_until='domcontentloaded', timeout=10000)  # 10초 타임아웃으로 재시도
            except Exception as e:
                print(f"Failed to load post {post_id}: {e}")
                return {
                    'content': "",
                    'attachments': [],
                    'images': []
                }
        
        try:
            # 게시글 내용 - div.ntt_cn 안의 내용 또는 두 번째 테이블
            content = ""
            
            # 방법 1: div.ntt_cn 찾기
            content_div = await page.query_selector('div.ntt_cn')
            if content_div:
                content = await content_div.inner_text()
            else:
                # 방법 2: 테이블 구조에서 찾기 (보통 두 번째 테이블)
                tables = await page.query_selector_all('table')
                if len(tables) >= 2:
                    content_table = tables[1]
                    content = await content_table.inner_text()
                elif len(tables) >= 1:
                    # 테이블이 하나만 있는 경우, colspan이 있는 td 찾기
                    tds_with_colspan = await page.query_selector_all('td[colspan]')
                    for td in tds_with_colspan:
                        td_text = await td.inner_text()
                        if len(td_text) > len(content):
                            content = td_text
            
            # 첨부파일 - 다양한 패턴 찾기
            attachments = []
            file_selectors = [
                'a[href*="download"]',
                'a[href*="file"]',
                '.fileList a',
                '.file_list a',
                'a[onclick*="download"]'
            ]
            
            for selector in file_selectors:
                file_links = await page.query_selector_all(selector)
                for link in file_links:
                    filename = await link.inner_text()
                    href = await link.get_attribute('href')
                    onclick = await link.get_attribute('onclick')
                    
                    # href가 없으면 onclick에서 URL 추출 시도
                    if not href and onclick:
                        # onclick에서 파일 정보 추출 로직 추가 가능
                        continue
                    
                    if filename and href and filename.strip():
                        # 중복 방지
                        if not any(att['filename'] == filename.strip() for att in attachments):
                            attachments.append({
                                'filename': filename.strip(),
                                'url': f"https://www.changwon.ac.kr{href}" if href.startswith('/') else href
                            })
            
            # 이미지 - 콘텐츠 내부의 이미지
            images = []
            img_selectors = [
                'div.ntt_cn img',
                'table img',
                '.content img',
                'img[src*="/upload/"]'
            ]
            
            for selector in img_selectors:
                img_elements = await page.query_selector_all(selector)
                for img in img_elements:
                    src = await img.get_attribute('src')
                    alt = await img.get_attribute('alt')
                    if src and not any(im['src'].endswith(src.split('/')[-1]) for im in images):
                        images.append({
                            'src': f"https://www.changwon.ac.kr{src}" if src.startswith('/') else src,
                            'alt': alt or ""
                        })
            
            return {
                'content': content.strip(),
                'attachments': attachments,
                'images': images
            }
        except Exception as e:
            print(f"Error getting post detail for {post_id}: {e}")
            return {
                'content': "",
                'attachments': [],
                'images': []
            }
    
    async def crawl(self, max_pages=None):
        """전체 크롤링 실행"""
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context()
            page = await context.new_page()
            
            try:
                # 첫 페이지 방문
                await page.goto(f"{self.base_url}?mi={self.menu_id}&bbsId={self.board_id}", wait_until='networkidle')
                
                # 전체 페이지 수 확인
                total_pages = await self.get_total_pages(page)
                # max_pages가 지정되지 않으면 전체 페이지 크롤링
                if max_pages:
                    total_pages = min(total_pages, max_pages)
                    print(f"Total pages to crawl: {total_pages} (limited by max_pages)")
                else:
                    print(f"Total pages to crawl: {total_pages} (all pages)")
                
                # 모든 페이지의 게시글 목록 수집
                all_posts = []
                for page_num in range(1, total_pages + 1):
                    print(f"Crawling page {page_num}/{total_pages}")
                    posts = await self.get_post_list(page, page_num)
                    all_posts.extend(posts)
                
                self.results['board_info']['total_posts'] = len(all_posts)
                
                # 각 게시글의 상세 내용 수집
                for i, post in enumerate(all_posts):
                    print(f"Getting details for post {i+1}/{len(all_posts)}: {post['title']}")
                    details = await self.get_post_detail(page, post['post_id'])
                    
                    # 상세 정보 병합
                    post.update(details)
                    self.results['posts'].append(post)
                    
                    # 너무 빠른 요청 방지
                    await asyncio.sleep(0.5)
                
            finally:
                await browser.close()
        
        return self.results
    
    def save_results(self, subfolder="학과게시판"):
        """결과를 JSON 파일로 저장"""
        output_dir = f"/home/jinsoo/Desktop/CWNU/changwon_cs_data/{subfolder}"
        os.makedirs(output_dir, exist_ok=True)
        
        filename = f"{self.board_name}_크롤링결과.json"
        filepath = os.path.join(output_dir, filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(self.results, f, ensure_ascii=False, indent=2)
        
        print(f"Results saved to: {filepath}")
        print(f"Total posts crawled: {len(self.results['posts'])}")
        
        return filepath