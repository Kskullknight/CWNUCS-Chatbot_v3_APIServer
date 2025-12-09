#!/usr/bin/env python3
"""
창원대학교 컴퓨터공학과 문서양식함 게시판 크롤러
Board ID: 2189
"""

import asyncio
from base_crawler import BaseBoardCrawler

class DocumentFormCrawler(BaseBoardCrawler):
    def __init__(self):
        super().__init__(
            board_name="문서양식함",
            board_id="2189",
            menu_id="6631"
        )

async def main():
    crawler = DocumentFormCrawler()
    await crawler.crawl()  # 전체 페이지 크롤링
    crawler.save_results()

if __name__ == "__main__":
    asyncio.run(main())