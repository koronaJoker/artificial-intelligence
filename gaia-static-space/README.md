---
title: GAIA Agent
emoji: 🕵️
colorFrom: indigo
colorTo: blue
sdk: static
pinned: false
license: mit
---

# GAIA Agent — static, free, browser-only

A ReAct agent that solves GAIA questions with Wikipedia + web reading, then submits
answers to the official Agents Course grader. Everything runs in the browser:
there is no server, the API key never leaves the tab, and no build step is needed.

## How to use

1. Pick a provider (Groq / OpenRouter / Gemini / OpenAI / custom).
2. Paste your API key. Free keys:
   - Groq — https://console.groq.com/keys
   - OpenRouter — https://openrouter.ai/keys (choose a `:free` model)
   - Gemini — https://aistudio.google.com/apikey
3. Enter your Hugging Face username — it must match the account you are signed in with.
4. Press **Run evaluation**.

If the score reaches 30% or more, go to
[Unit4-Final-Certificate](https://huggingface.co/spaces/agents-course/Unit4-Final-Certificate),
sign in and request the official certificate.

## Tools

| Tool | Backend | CORS |
|---|---|---|
| `search_wikipedia` | MediaWiki API | allowed |
| `read_wikipedia` | MediaWiki API | allowed |
| `fetch_url` | public CORS proxies | best effort |
| `calculate` | local JS | — |

Wikipedia is the reliable path. `fetch_url` depends on public proxies, so it can
fail on some sites — the agent is instructed to fall back to Wikipedia.

## Notes

- Answers and progress are cached in `localStorage`; enable **resume** to continue
  where you stopped without re-spending API quota.
- 20 questions × up to 9 steps is a lot of calls. On a free tier, run 5 questions
  first to sanity-check your key and model.
- Model quality dominates the score. On Groq prefer `openai/gpt-oss-120b`;
  `llama-3.3-70b-versatile` was retired on 2026-08-16.
