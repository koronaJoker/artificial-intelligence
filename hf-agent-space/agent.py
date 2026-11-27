"""GAIA research agent built with smolagents.

The agent answers GAIA-style questions with a small ReAct loop over
web search + page reading tools. It is deliberately model-agnostic:
any chat model exposed through the HF Inference Providers router works.
"""

from __future__ import annotations

import os
import re
import logging
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout

from smolagents import (
    DuckDuckGoSearchTool,
    InferenceClientModel,
    OpenAIServerModel,
    ToolCallingAgent,
    VisitWebpageTool,
)

logger = logging.getLogger(__name__)

DEFAULT_MODEL_ID = os.getenv("AGENT_MODEL_ID", "Qwen/Qwen3-32B")
DEFAULT_MAX_STEPS = int(os.getenv("AGENT_MAX_STEPS", "12"))
DEFAULT_TIMEOUT_S = int(os.getenv("AGENT_TIMEOUT_SECONDS", "420"))

TASK_TEMPLATE = """You are solving a task from the GAIA benchmark. Accuracy matters more than speed.

Rules:
1. Break the question into the facts you need, then look each one up.
2. Use `web_search` and `visit_webpage` for facts that may have changed or that you are unsure about.
3. Never invent an answer. If sources disagree, prefer the most authoritative one.
4. GAIA answers are short: a number, a name, a date, a short phrase. No explanations.
5. When finished, reply with exactly one line:
   Final answer: <answer>

Question:
{question}
"""

_FINAL_RE = re.compile(r"final answer\s*[:\-]\s*(.+)", re.IGNORECASE | re.DOTALL)


def extract_final_answer(text: str, question: str) -> str:
    """Pull a short answer out of the agent trace, with sane fallbacks."""
    if not text:
        return "UNKNOWN"

    match = _FINAL_RE.search(text)
    if match:
        answer = match.group(1).strip()
    else:
        answer = text.strip().splitlines()[-1].strip()

    # Keep only the first line / sentence: GAIA graders compare exact-ish strings.
    answer = answer.split("\n")[0].strip()
    answer = re.sub(r"^(the answer is|answer)\s*[:\-]\s*", "", answer, flags=re.IGNORECASE)
    answer = answer.strip(" \"'`.")
    return answer or "UNKNOWN"


def build_model(token: str | None = None, model_id: str | None = None):
    """HF router by default; any OpenAI-compatible endpoint via AGENT_BASE_URL.

    Examples of the latter: Groq, OpenRouter, Gemini's /v1beta/openai, vLLM.
    """
    model_id = model_id or DEFAULT_MODEL_ID
    token = token or os.getenv("HF_TOKEN") or os.getenv("AGENT_API_KEY")
    base_url = os.getenv("AGENT_BASE_URL")

    if base_url:
        if not token:
            raise ValueError("AGENT_BASE_URL is set but no AGENT_API_KEY was provided.")
        return OpenAIServerModel(
            model_id=model_id,
            api_base=base_url,
            api_key=token,
            temperature=0.2,
            max_tokens=2048,
        )

    if not token:
        raise ValueError(
            "No Hugging Face token. Set the HF_TOKEN Space secret "
            "or paste a token with 'Inference Providers' permission."
        )
    return InferenceClientModel(
        model_id=model_id,
        token=token,
        temperature=0.2,
        max_tokens=2048,
    )


def build_agent(token: str | None = None, model_id: str | None = None) -> ToolCallingAgent:
    return ToolCallingAgent(
        tools=[
            DuckDuckGoSearchTool(),
            VisitWebpageTool(max_output_length=6000),
        ],
        model=build_model(token, model_id),
        max_steps=DEFAULT_MAX_STEPS,
        verbosity_level=0,
    )


class GaiaAgent:
    """Callable agent: question in, short answer out."""

    def __init__(self, token: str | None = None, model_id: str | None = None,
                 timeout_s: int = DEFAULT_TIMEOUT_S):
        self.token = token or os.getenv("HF_TOKEN")
        self.model_id = model_id or DEFAULT_MODEL_ID
        self.timeout_s = timeout_s
        # Fail fast with a clear error if credentials are missing.
        build_model(self.token, self.model_id)

    def _solve(self, question: str) -> str:
        agent = build_agent(self.token, self.model_id)
        trace = agent.run(TASK_TEMPLATE.format(question=question))
        return extract_final_answer(str(trace), question)

    def __call__(self, question: str) -> str:
        logger.info("Solving: %s", question[:80])
        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(self._solve, question)
            try:
                return future.result(timeout=self.timeout_s)
            except FutureTimeout:
                logger.warning("Timeout after %ss", self.timeout_s)
                return "TIMEOUT"
            except Exception as exc:  # keep one bad question from killing the run
                logger.exception("Agent failed: %s", exc)
                return "AGENT ERROR"
