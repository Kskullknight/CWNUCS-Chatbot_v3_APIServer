#!/usr/bin/env python3
"""
창원대학교 컴퓨터공학과 봉림소프트웨어대전 게시판 크롤러
Board ID: 2194
"""

import asyncio
from base_crawler import BaseBoardCrawler

class BongrimSoftwareCrawler(BaseBoardCrawler):
    def __init__(self):
        super().__init__(
            board_name="봉림소프트웨어대전",
            board_id="2194",
            menu_id="6642"
        )

async def main():
    crawler = BongrimSoftwareCrawler()
    await crawler.crawl()  # 전체 페이지 크롤링
    crawler.save_results(subfolder="커뮤니티")

if __name__ == "__main__":
    asyncio.run(main())