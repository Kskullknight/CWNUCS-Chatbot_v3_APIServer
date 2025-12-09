from app.core.RAG.reranker.BaseRernker import BaseReranker, BaseDocument
from FlagEmbedding import FlagReranker

class FlagRerankerWapper(BaseReranker):
    def __init__(self, 
        model: str = 'BAAI/bge-reranker-v2-m3',
        use_fp16=True,
        devices="cuda:0"
    ):
        super().__init__()
        self.reranker = FlagReranker(model, use_fp16=use_fp16, devices=devices)
    

    def rerank_documents(self, query:str, documents: list[BaseDocument]) -> list[BaseDocument]:
        scores = self.reranker.compute_score(
            [(query, document.content) for document in documents ],
            normalize=True
        )

        for document, score in zip(documents, scores):
            document.reranker_score = score
        
        results = sorted(documents, key=lambda x:x.reranker_score, reverse=True)

        seen_numbers = set()
        unique_results = []

        for result in results:
            number = result.id
            if number and number not in seen_numbers:
                seen_numbers.add(number)
                unique_results.append(result)
    
        return unique_results

if __name__ == "__main__":
    from sentence_transformers import SentenceTransformer
    from RAG.documents.DataLoader import dataloader
    from RAG.retriever.jinsooRetriever import jinssooRetriever
    from RAG.retriever.CHumkRetriever import ChunkRetriever

    embedding_model = SentenceTransformer("Qwen/Qwen3-Embedding-8B")
    data = dataloader.documenets
    re = ChunkRetriever( data, embedding_model, )

    dc = re.retrieve_documents("장학금")

    reranker = FlagRerankerWapper()

    all_results = reranker.rerank_documents("장학금", dc)
    print(f"\n전체 결과 개수: {len(all_results)}")
        
    print(f"\nRetieve 완료! 상위 5개 결과:")

    for i, result in enumerate(all_results[:10]):
        print(f"\n{i+1}. 점수: {result.reranker_scoer:.4f}")
        print(f"   메타데이터: {result.metadata}")
        print(f"   내용 미리보기: {result.content[:100]}...")