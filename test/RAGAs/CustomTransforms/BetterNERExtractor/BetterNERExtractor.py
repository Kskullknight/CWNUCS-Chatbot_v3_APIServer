import typing as t
from dataclasses import dataclass

from ragas.prompt import PydanticPrompt
from ragas.testset.graph import Node
from ragas.testset.transforms.extractors.llm_based import (
    NEROutput,
    TextWithExtractionLimit,
    NERExtractor
)

from BetterNERPrompt import BetterNERPrompt


@dataclass
class BetterNERExtractor(NERExtractor):
    """
    Extracts named entities from the given text.

    Attributes
    ----------
    property_name : str
        The name of the property to extract. Defaults to "entities".
    prompt : NERPrompt
        The prompt used for extraction.
    """

    prompt: PydanticPrompt[TextWithExtractionLimit, NEROutput] = BetterNERPrompt()

    async def extract(self, node: Node) -> t.Tuple[str, t.List[str]]:
        node_text = node.get_property("page_content")
        if node_text is None:
            return self.property_name, []
        chunks = self.split_text_by_token_limit(node_text, self.max_token_limit)
        entities = []
        for chunk in chunks:
            result = await self.prompt.generate(
                self.llm,
                data=TextWithExtractionLimit(text=chunk, max_num=self.max_num_entities),
            )
            entities.extend(result.entities)

        return self.property_name, list(set(entities))

