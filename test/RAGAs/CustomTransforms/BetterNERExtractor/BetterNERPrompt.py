import typing as t

from ragas.testset.transforms.extractors.llm_based import (
    NEROutput,
    NERPrompt,
    TextWithExtractionLimit,
)

class BetterNERPrompt(NERPrompt):
    instruction: str = (
        "Extract the named entities from the given text, limiting the output to the top entities. "
        "Focus on identifying specific names of people, organizations, locations, laws, regulations, and other proper nouns. "
        "Broadly exclude common nouns, dates, monetary values, and document-specific references like article or clause numbers (e.g., 'Chapter 0', 'Article 0', and all similar patterns). "
        "Ensure the number of entities does not exceed the specified maximum."
    )
    examples: t.List[t.Tuple[TextWithExtractionLimit, NEROutput]] = [
        (
            TextWithExtractionLimit(
                text="""Elon Musk, the CEO of Tesla and SpaceX, announced plans to expand operations to new locations in Europe and Asia.
                This expansion is expected to create thousands of jobs, particularly in cities like Berlin and Shanghai.""",
                max_num=10,
            ),
            NEROutput(
                entities=[
                    "Elon Musk",
                    "Tesla",
                    "SpaceX",
                    "Europe",
                    "Asia",
                    "Berlin",
                    "Shanghai",
                ]
            ),
        ),
    ]