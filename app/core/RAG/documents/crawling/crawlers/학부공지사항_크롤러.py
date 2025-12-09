#!/usr/bin/env python3
"""
창원대학교 컴퓨터공학과 학부공지사항 게시판 크롤러
Board ID: 2187
"""

import asyncio
from base_crawler import BaseBoardCrawler

class UndergraduateNoticeCrawler(BaseBoardCrawler):
    def __init__(self):
        super().__init__(
            board_name="학부공지사항",
            board_id="2187",
            menu_id="6627"
        )

async def main():
    crawler = UndergraduateNoticeCrawler()
    await crawler.crawl()  # 전체 페이지 크롤링
    crawler.save_results(subfolder="학과게시판")

if __name__ == "__main__":
    asyncio.run(main())