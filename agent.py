"""LangChain (1.x) tool-calling agent that produces the investment report.

Uses ``create_agent`` (LangGraph-based) — the replacement for the legacy
``AgentExecutor`` / ``create_tool_calling_agent`` — backed by Gemini.
"""
from langchain.agents import create_agent
from langchain_google_genai import ChatGoogleGenerativeAI

import config
from prompts.researcher import RESEARCHER_SYSTEM_PROMPT
from tools.property_fetcher import fetch_listing
from tools.web_search import search_tool

llm = ChatGoogleGenerativeAI(
    model=config.GEMINI_MODEL,
    temperature=0,
    max_output_tokens=config.GEMINI_MAX_TOKENS,
    google_api_key=config.GOOGLE_API_KEY,
)

tools = [search_tool, fetch_listing]

# Compiled LangGraph agent. Invoke with {"messages": [("human", "...")]}.
executor = create_agent(
    llm,
    tools,
    system_prompt=RESEARCHER_SYSTEM_PROMPT,
)
