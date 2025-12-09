#!/usr/bin/env python3
"""
창원대학교 컴퓨터공학과 자유게시판 크롤러
Board ID: 2190
"""

import asyncio
from base_crawler import BaseBoardCrawler

class FreeBoardCrawler(BaseBoardCrawler):
    def __init__(self):
        super().__init__(
            board_name="자유게시판",
            board_id="2190",
            menu_id="6634"
        )

async def main():
    crawler = FreeBoardCrawler()
    await crawler.crawl()  # 전체 페이지 크롤링
    crawler.save_results(subfolder="커뮤니티")

if __name__ == "__main__":
    asyncio.run(main())