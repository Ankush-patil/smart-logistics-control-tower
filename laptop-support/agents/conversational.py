"""Conversational agent for the Laptop Support Copilot."""
from langchain_core.language_models import BaseChatModel
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import Runnable

from ontology import ClassificationResult
from prompts import CLASSIFICATION_SYSTEM_PROMPT

CLASSIFICATION_PROMPT = ChatPromptTemplate.from_messages(
    [
        ("system", CLASSIFICATION_SYSTEM_PROMPT),
        ("human", "{message}"),
    ]
)

def build_classification_chain(
    model: BaseChatModel,
) -> Runnable[dict[str, str], ClassificationResult]:
    """Build a classification chain using the supplied chat model."""

    structured_model = model.with_structured_output(
        ClassificationResult
    )

    return CLASSIFICATION_PROMPT | structured_model