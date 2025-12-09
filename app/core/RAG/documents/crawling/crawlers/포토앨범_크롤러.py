#!/usr/bin/env python3
"""
창원대학교 컴퓨터공학과 포토앨범 게시판 크롤러
Board ID: 4312
"""

import asyncio
from base_crawler import BaseBoardCrawler

class PhotoAlbumCrawler(BaseBoardCrawler):
    def __init__(self):
        super().__init__(
            board_name="포토앨범",
            board_id="4312",
            menu_id="13472"
        )

async def main():
    crawler = PhotoAlbumCrawler()
    await crawler.crawl()  # 전체 페이지 크롤링
    crawler.save_results(subfolder="커뮤니티")

if __name__ == "__main__":
    asyncio.run(main())