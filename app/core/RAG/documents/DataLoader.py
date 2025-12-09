from app.core.RAG.documents.BaseReader import BaseReader
from app.core.RAG.documents.crawling.JsonReader import JsonReader

class DataLoader:
    def __init__(self, readers: list[BaseReader]):
        self.documenets = []

        for reader in readers:
            self.documenets.extend(reader.get_all_document())
        

dataloader = DataLoader([JsonReader()])

if __name__ == "__main__":
    print(dataloader.documenets[:10])