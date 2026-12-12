"""Conversational agent for the Laptop Support Copilot."""

from langchain_core.prompts import ChatPromptTemplate
from prompts import CLASSIFICATION_SYSTEM_PROMPT

CLASSIFICATION_PROMPT = ChatPromptTemplate.from_messages(
    [
        ("system", CLASSIFICATION_SYSTEM_PROMPT),
        ("human", "{message}"),
    ]
)