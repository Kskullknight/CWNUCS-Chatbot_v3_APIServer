import typing as t
from dataclasses import dataclass

from ragas.prompt import PydanticPrompt
from ragas.testset.graph import Node
from ragas.testset.transforms.extractors.llm_based import (
    NEROutput,
    TextWithExtractionLimit,
    KeyphrasesExtractor
)

from .BetterKeyphrasesPrompt import BetterKeyphrasesPrompt

@dataclass
class BetterKeyphrasesExtractor(KeyphrasesExtractor):
    """
    Extracts named entities from the given text.

    Attributes
    ----------
    property_name : str
        The name of the property to extract. Defaults to "entities".
    prompt : NERPrompt
        The prompt used for extraction.
    """

    prompt: PydanticPrompt[TextWithExtractionLimit, NEROutput] = BetterKeyphrasesPrompt()

    async def extract(self, node: Node) -> t.Tuple[str, t.Any]:
        node_text = node.get_property("page_content")
        if node_text is None:
            return self.property_name, None
        chunks = self.split_text_by_token_limit(node_text, self.max_token_limit)
        keyphrases = []
        for chunk in chunks:
            result = await self.prompt.generate(
                self.llm, data=TextWithExtractionLimit(text=chunk, max_num=self.max_num)
            )
            keyphrases.extend(result.keyphrases)
        return self.property_name, keyphrases



