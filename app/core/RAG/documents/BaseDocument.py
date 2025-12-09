from dataclasses import dataclass

from pydantic import Field


@dataclass
class BaseDocument:
    id: int
    title: str
    content: str
    metadata: dict = Field(default_factory={})
    # date
    # number
    # Author
    # Views
    # Url
    retriever_score: int = Field(default=0.0)
    reranker_score: int = Field(default=0.0)