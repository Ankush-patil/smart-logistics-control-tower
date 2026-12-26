"""Conversational agent for the Laptop Support Copilot."""

import os

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import SystemMessage
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import Runnable
from langchain_openai import ChatOpenAI
from ontology import ClassificationResult
from prompts import CLASSIFICATION_SYSTEM_PROMPT

GROQ_BASE_URL = "https://api.groq.com/openai/v1"
GROQ_MODEL_NAME = "openai/gpt-oss-120b"

from langchain_core.messages import HumanMessage


from state import SupportState

CLASSIFICATION_PROMPT = ChatPromptTemplate.from_messages(
    [
        SystemMessage(content=CLASSIFICATION_SYSTEM_PROMPT),
        ("human", "{message}"),
    ]
)


def create_chat_model() -> ChatOpenAI:
    """Create a Groq-compatible chat model without invoking it."""

    api_key = os.getenv("GROQ_API_KEY", "").strip()

    if not api_key:
        raise ValueError("GROQ_API_KEY environment variable is required.")

    return ChatOpenAI(
        model=GROQ_MODEL_NAME,
        api_key=api_key,
        base_url=GROQ_BASE_URL,
        temperature=0.0,
        timeout=30.0,
        max_retries=2,
    )


def build_classification_chain(
    model: BaseChatModel,
) -> Runnable[dict[str, str], ClassificationResult]:
    """Build a classification chain using the supplied chat model."""

    structured_model = model.with_structured_output(
        ClassificationResult,
        method="function_calling",
        strict=False,
    )

    return CLASSIFICATION_PROMPT | structured_model


def classify_issue(
    message: str,
    chain: Runnable[dict[str, str], ClassificationResult],
) -> ClassificationResult:
    """Classify a customer-reported laptop issue."""

    if not message.strip():
        raise ValueError("Customer message must not be empty.")

    return chain.invoke({"message": message})

