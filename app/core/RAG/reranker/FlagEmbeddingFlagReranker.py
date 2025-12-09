from FlagEmbedding import FlagReranker

reranker = FlagReranker('BAAI/bge-reranker-v2-m3', use_fp16=True, devices="cuda:0")

# [question, content, metadata]
def reranking(documents: list[str]) -> list[str]:

    # compute_score 함수는 [0], [1] 만 사용하고 뒤에 메타데이터는 그대로 리턴함
    scores = reranker.compute_score(documents, normalize=True)
    """title = [질문, 검색결과, 메타데이터]"""

    # [[content, score, metadata]]
    results = [[document[1], score, document[2]] for document, score in zip(documents, scores)]
    results = sorted(results, key=lambda x:x[1], reverse=True)
    print(f"\n[reranking]Reranking 완료! 상위 5개 결과:")
    # for i, result in enumerate(results[:5]):
    #     print(f"\n{i+1}. 점수: {result[1]:.4f}")
    #     print(f"   메타데이터: {result[2]}")
        # print(f"   내용 미리보기: {result[0][:100]}...")
    
    
    # 희소검색과 밀집검색에서 둘다 매칭이 된 경우의 중복을 제거하는 코드임
    seen_numbers = set()
    unique_results = []
    
    for result in results:
        print(result)
        number = result[2][2].get('number')
        if number and number not in seen_numbers:
            seen_numbers.add(number)
            unique_results.append(result)
    
    return unique_results