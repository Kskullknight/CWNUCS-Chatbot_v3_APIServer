#!/usr/bin/env python3
"""
창원대학교 컴퓨터공학과 대학원공지사항 게시판 크롤러
Board ID: 2188
"""

import asyncio
from base_crawler import BaseBoardCrawler

class GraduateNoticeCrawler(BaseBoardCrawler):
    def __init__(self):
        super().__init__(
            board_name="대학원공지사항",
            board_id="2188",
            menu_id="6629"
        )

async def main():
    crawler = GraduateNoticeCrawler()
    await crawler.crawl()  # 전체 페이지 크롤링
    crawler.save_results()

if __name__ == "__main__":
    asyncio.run(main())