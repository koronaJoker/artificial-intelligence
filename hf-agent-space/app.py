"""Hugging Face Agents Course - final assignment Space.

Two tabs:
  * Evaluation - runs every official question through the agent, submits the
    answers to the course grader and shows the resulting score.
  * Playground - chat with the same agent on a single question, using either
    the Space secret or a token you paste in (never stored server-side).
"""

from __future__ import annotations

import os
import logging

import gradio as gr
import pandas as pd
import requests

from agent import DEFAULT_MODEL_ID, GaiaAgent

logging.basicConfig(level=logging.INFO)

DEFAULT_API_URL = "https://agents-course-unit4-scoring.hf.space"
THRESHOLD = 30

agent_code_url = (
    f"https://huggingface.co/spaces/{os.getenv('SPACE_ID', 'your-username/your-space')}/tree/main"
)


def _resolve_token(pasted: str | None) -> str | None:
    return (pasted or "").strip() or os.getenv("HF_TOKEN")


def _agent(token: str | None, model_id: str | None) -> GaiaAgent:
    return GaiaAgent(token=token, model_id=(model_id or "").strip() or DEFAULT_MODEL_ID)


def run_and_submit_all(profile: gr.OAuthProfile | None, token: str, model_id: str):
    if profile is None:
        return "Please sign in with Hugging Face first (the button on the left).", None

    username = profile.username
    try:
        agent = _agent(_resolve_token(token), model_id)
    except Exception as exc:
        return f"Cannot initialise the agent: {exc}", None

    try:
        response = requests.get(f"{DEFAULT_API_URL}/questions", timeout=30)
        response.raise_for_status()
        questions = response.json()
    except Exception as exc:
        return f"Could not fetch questions: {exc}", None

    answers, rows = [], []
    for item in questions:
        task_id, question = item.get("task_id"), item.get("question")
        if not task_id or question is None:
            continue
        try:
            answer = agent(question)
        except Exception as exc:
            answer = f"AGENT ERROR: {exc}"
        answers.append({"task_id": task_id, "submitted_answer": answer})
        rows.append({"Task ID": task_id, "Question": question, "Answer": answer})

    if not answers:
        return "The agent produced no answers.", pd.DataFrame(rows)

    payload = {"username": username.strip(), "agent_code": agent_code_url, "answers": answers}
    try:
        response = requests.post(f"{DEFAULT_API_URL}/submit", json=payload, timeout=300)
        response.raise_for_status()
        result = response.json()
    except Exception as exc:
        return f"Submission failed: {exc}", pd.DataFrame(rows)

    score = result.get("score", "N/A")
    status = (
        f"User: {result.get('username')}\n"
        f"Score: {score}% ({result.get('correct_count', '?')}/{result.get('total_attempted', '?')} correct)\n"
        f"{result.get('message', '')}\n"
    )
    if isinstance(score, (int, float)) and score >= THRESHOLD:
        status += (
            f"\nPassed! Now open https://huggingface.co/spaces/agents-course/Unit4-Final-Certificate , "
            "sign in and request your official certificate."
        )
    return status, pd.DataFrame(rows)


def chat_once(question: str, token: str, model_id: str):
    if not question.strip():
        return "Enter a question."
    try:
        agent = _agent(_resolve_token(token), model_id)
        return agent(question)
    except Exception as exc:
        return f"Error: {exc}"


with gr.Blocks(title="GAIA Agent - Agents Course final project") as demo:
    gr.Markdown("# 🕵️ GAIA Agent — Agents Course final project")
    gr.Markdown(
        f"Model: `{DEFAULT_MODEL_ID}` (override below). "
        "The evaluation tab runs all official questions and submits them to the course grader."
    )

    with gr.Row():
        token_box = gr.Textbox(
            label="HF token (optional, spaces secret is used if empty)",
            type="password",
            placeholder="hf_...",
            scale=3,
        )
        model_box = gr.Textbox(label="Model id", value=DEFAULT_MODEL_ID, scale=2)

    with gr.Tab("Evaluation & submission"):
        gr.Markdown(
            "Sign in, then press the button. This runs the whole question set and can take a while."
        )
        login = gr.LoginButton()
        run_btn = gr.Button("Run evaluation & submit all answers", variant="primary")
        status = gr.Textbox(label="Result", lines=6, interactive=False)
        table = gr.DataFrame(label="Answers", wrap=True)
        run_btn.click(
            run_and_submit_all,
            inputs=[token_box, model_box],
            outputs=[status, table],
        )

    with gr.Tab("Playground"):
        question = gr.Textbox(label="Question", lines=2)
        ask = gr.Button("Ask the agent")
        answer = gr.Textbox(label="Answer", lines=4)
        ask.click(chat_once, inputs=[question, token_box, model_box], outputs=answer)

demo.launch()
