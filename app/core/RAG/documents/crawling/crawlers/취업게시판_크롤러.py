#!/usr/bin/env python3
"""
창원대학교 컴퓨터공학과 취업게시판 크롤러
Board ID: 2192
"""

import asyncio
from base_crawler import BaseBoardCrawler

class JobBoardCrawler(BaseBoardCrawler):
    def __init__(self):
        super().__init__(
            board_name="취업게시판",
            board_id="2192",
            menu_id="6638"
        )

async def main():
    crawler = JobBoardCrawler()
    await crawler.crawl()  # 전체 페이지 크롤링
    crawler.save_results(subfolder="커뮤니티")

if __name__ == "__main__":
    asyncio.run(main())