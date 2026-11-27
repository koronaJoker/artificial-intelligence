---
title: GAIA Agent
emoji: 🕵️
colorFrom: indigo
colorTo: purple
sdk: gradio
sdk_version: 5.25.2
app_file: app.py
pinned: false
hf_oauth: true
hf_oauth_expiration_minutes: 480
---

# GAIA Agent — Agents Course final project

A smolagents ReAct agent that solves GAIA-style questions with web search and
page reading, runs the official course evaluation set and submits the answers.

## Run it

1. Open the **Evaluation & submission** tab.
2. Sign in with the Hugging Face button (OAuth, no token needed).
3. Press **Run evaluation & submit all answers**.
4. Score ≥ 30% → open
   [Unit4-Final-Certificate](https://huggingface.co/spaces/agents-course/Unit4-Final-Certificate)
   and request the official certificate.

## Configuration

| Variable | Default | Meaning |
|---|---|---|
| `AGENT_MODEL_ID` | `Qwen/Qwen3-32B` | Any model on the HF Inference Providers router |
| `AGENT_MAX_STEPS` | `12` | ReAct steps per question |
| `AGENT_TIMEOUT_SECONDS` | `420` | Per-question hard timeout |
| `HF_TOKEN` | — | Space secret with *Inference Providers* permission |

The playground accepts a pasted token for testing; it is only held in memory
for the duration of one request.
