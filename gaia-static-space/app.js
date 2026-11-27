/* GAIA agent that runs fully in the browser.
 * No backend, no build step, no telemetry: the API key lives in this tab only.
 */

const GRADER = "https://agents-course-unit4-scoring.hf.space";
const SPACE_URL = "https://huggingface.co/spaces/Crownhahaha/gaia-agent";
const STORAGE_KEY = "gaia-static-answers-v1";
const MAX_STEPS = 9;
const CALL_TIMEOUT_MS = 90_000;
const QUESTION_TIMEOUT_MS = 300_000;

const PROVIDERS = {
  groq: {
    base: "https://api.groq.com/openai/v1",
    model: "openai/gpt-oss-120b",
    models: ["openai/gpt-oss-120b", "qwen/qwen3.8-27b", "openai/gpt-oss-20b"],
    hint: "Free tier: console.groq.com/keys. Note: llama-3.3-70b-versatile was retired on 2026-08-16.",
  },
  openrouter: {
    base: "https://openrouter.ai/api/v1",
    model: "deepseek/deepseek-chat-v3-0324:free",
    models: [
      "deepseek/deepseek-chat-v3-0324:free",
      "meta-llama/llama-3.3-70b-instruct:free",
      "qwen/qwen3-235b-a22b:free",
    ],
    hint: "Free models: openrouter.ai/models?max_price=0. Look for the :free suffix.",
  },
  gemini: {
    base: "https://generativelanguage.googleapis.com/v1beta/openai",
    model: "gemini-3.5-flash",
    models: [
      "gemini-3.8-flash",
      "gemini-3.5-flash",
      "gemini-3.5-flash-lite",
      "gemini-3.1-flash-lite",
      "gemini-3.1-pro-preview",
    ],
    hint: "Free tier: aistudio.google.com/apikey. gemini-2.5-flash is retired — use 3.x.",
  },
  deepseek: {
    base: "https://api.deepseek.com/v1",
    model: "deepseek-chat",
    models: ["deepseek-chat", "deepseek-reasoner"],
    hint: "Paid: platform.deepseek.com/api_keys. Keys start with sk-. deepseek-chat is the fast one.",
  },
  openai: {
    base: "https://api.openai.com/v1",
    model: "gpt-4.1-mini",
    models: ["gpt-4.1-mini", "gpt-4.1", "gpt-4o-mini"],
    hint: "Paid. Any OpenAI-compatible key works.",
  },
  custom: { base: "", model: "", models: [], hint: "Any OpenAI-compatible endpoint, e.g. vLLM or Ollama." },
};

const SYSTEM = `You are a meticulous research agent solving questions from the GAIA benchmark.
You work in a loop. On each turn you either call ONE tool or give the final answer.

Available tools:
- search_wikipedia(query)        -> list of matching English Wikipedia articles
- read_wikipedia(title)          -> full plain text of an article
- fetch_url(url)                 -> readable text of a web page
- calculate(expression)          -> evaluate arithmetic

Reply with EXACTLY one of these two shapes and nothing else:

Thought: <one short sentence about what you still need>
Action: <tool name>
Action Input: <the argument as plain text, no quotes or JSON>

or, when you know the answer:

Thought: <one short sentence>
Final Answer: <the answer>

Rules:
- One action per reply. Never write an Observation yourself; the system provides it.
- Prefer search_wikipedia for factual and historical questions, then read_wikipedia.
- Use fetch_url for news, product pages, sports results and anything not on Wikipedia.
- Never guess. If two sources disagree, check a third.
- The final answer must be short and literal: a number, a name, a date or a brief phrase.
- No explanations, no citations, no punctuation at the end.`;

// ---------------------------------------------------------------- state

const state = {
  questions: [],
  answers: {},
  running: false,
  cancelled: false,
};

const $ = (id) => document.getElementById(id);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function log(msg, cls = "") {
  const el = $("log");
  const line = document.createElement("span");
  if (cls) line.className = cls;
  line.textContent = msg + "\n";
  el.appendChild(line);
  el.scrollTop = el.scrollHeight;
}

function loadSaved() {
  try {
    return JSON.parse(localStorage.getItem(STORAGE_KEY) || "{}");
  } catch {
    return {};
  }
}

function saveAnswers() {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(state.answers));
  } catch {
    /* private mode: ignore */
  }
}

// ---------------------------------------------------------------- provider

function fillModelSelect(models, preferred) {
  const sel = $("model");
  sel.innerHTML = "";
  for (const id of models) {
    const opt = document.createElement("option");
    opt.value = id;
    opt.textContent = id;
    sel.appendChild(opt);
  }
  if (preferred && models.includes(preferred)) sel.value = preferred;
}

function currentModel() {
  return ($("modelCustom").value.trim() || $("model").value || "").trim();
}

function applyProvider(name) {
  const p = PROVIDERS[name];
  $("baseUrl").value = p.base;
  $("modelCustom").value = "";
  fillModelSelect(p.models, p.model);
  $("model").value = p.model;
  $("providerHint").textContent = p.hint;
}

async function loadModels() {
  const base = $("baseUrl").value.trim().replace(/\/$/, "");
  const key = $("apiKey").value.trim();
  if (!base || !key) return log("Set base URL and API key first.", "warn");

  try {
    const res = await fetch(`${base}/models`, { headers: { Authorization: `Bearer ${key}` } });
    const raw = await res.text();
    if (!res.ok) throw new Error(`${res.status} ${raw.slice(0, 200)}`);
    const json = JSON.parse(raw);
    const ids = (json.data || json.models || [])
      .map((m) => m.id || m.name)
      .filter(Boolean)
      .map((id) => id.replace(/^models\//, ""))
      .filter((id) => !/embed|whisper|tts|speech|image|audio|moderation|guard|orpheus/i.test(id))
      .sort();

    if (!ids.length) throw new Error("the provider returned an empty model list");

    const preferred =
      ids.find((id) => /3\.5-flash$/.test(id)) ||
      ids.find((id) => /flash/i.test(id) && !/lite/i.test(id)) ||
      ids.find((id) => /gpt-oss-120b/i.test(id)) ||
      ids.find((id) => /instruct|chat/i.test(id)) ||
      ids[0];

    fillModelSelect(ids, preferred);
    $("modelCustom").value = "";
    log(`Loaded ${ids.length} models. Selected: ${$("model").value}`, "obs");
  } catch (err) {
    log(`Could not load models: ${err.message}`, "err");
    log("The built-in list still works — pick a model from the dropdown or type one in 'Custom model id'.", "warn");
  }
}

// ---------------------------------------------------------------- LLM

let lastCallAt = 0;

function gapMs() {
  return Math.max(0, Number($("gap")?.value ?? 2)) * 1000;
}

async function chat(messages) {
  const base = $("baseUrl").value.trim().replace(/\/$/, "");
  const key = $("apiKey").value.trim();
  const model = currentModel();
  if (!base || !key || !model) throw new Error("base URL, API key and model are required");

  const isReasoner = /reasoner/i.test(model);
  const body = { model, messages, max_tokens: 1600 };
  // deepseek-reasoner rejects sampling parameters; reasoning models are slower.
  if (!isReasoner) body.temperature = 0.2;
  // gpt-oss on Groq defaults to medium reasoning and can spend the whole
  // completion budget on hidden reasoning, returning empty content.
  if (/gpt-oss/i.test(model) && /groq\.com/.test(base)) body.reasoning_effort = "low";

  const callTimeout = isReasoner ? 240_000 : CALL_TIMEOUT_MS;

  for (let attempt = 0; attempt < 6; attempt++) {
    // Client-side pacing: free tiers are usually 10-15 requests/minute.
    const waitGap = gapMs() - (Date.now() - lastCallAt);
    if (waitGap > 0) await sleep(waitGap);
    lastCallAt = Date.now();

    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), callTimeout);
    try {
      const res = await fetch(`${base}/chat/completions`, {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${key}` },
        body: JSON.stringify(body),
        signal: ctrl.signal,
      });
      clearTimeout(timer);

      if (res.status === 429 || res.status >= 500) {
        const text = (await res.text()).slice(0, 300);
        const retryAfter = Number(res.headers.get("retry-after"));
        const backoff = [8000, 20000, 45000, 90000, 120000, 180000][attempt] ?? 180000;
        const wait = retryAfter > 0 ? retryAfter * 1000 : backoff;
        const quota = /quota|per day|daily|RPD|exceeded/i.test(text);
        log(
          `Provider busy (${res.status})${quota ? " — looks like a quota limit" : ""}, waiting ${Math.round(wait / 1000)}s (try ${attempt + 1}/6)`,
          "warn"
        );
        await sleep(wait);
        continue;
      }
      if (!res.ok) {
        const text = (await res.text()).slice(0, 400);
        const err = new Error(`${res.status}: ${text}`);
        err.fatal = res.status === 401 || res.status === 403 || res.status === 402;
        throw err;
      }
      const json = await res.json();
      const content = json.choices?.[0]?.message?.content;
      if (!content) throw new Error("empty completion");
      return content.trim();
    } catch (err) {
      clearTimeout(timer);
      if (err.name === "AbortError") throw new Error("model call timed out");
      throw err;
    }
  }
  const rateErr = new Error("provider kept returning 429/5xx after 6 attempts");
  rateErr.rateLimited = true;
  throw rateErr;
}

// ---------------------------------------------------------------- tools

function stripHtml(html) {
  const doc = new DOMParser().parseFromString(html, "text/html");
  doc.querySelectorAll("script,style,noscript,svg,nav,footer,header").forEach((n) => n.remove());
  return (doc.body?.textContent || "")
    .replace(/\s+/g, " ")
    .trim();
}

async function withTimeout(promise, ms) {
  const ctrl = new Promise((_, rej) => setTimeout(() => rej(new Error("tool timeout")), ms));
  return Promise.race([promise, ctrl]);
}

async function searchWikipedia(query) {
  const url =
    "https://en.wikipedia.org/w/api.php?action=query&list=search&srlimit=5&format=json&origin=*&srsearch=" +
    encodeURIComponent(query);
  const res = await withTimeout(fetch(url), 20_000);
  if (!res.ok) throw new Error(`wikipedia search ${res.status}`);
  const json = await res.json();
  const hits = json.query?.search || [];
  if (!hits.length) return `No Wikipedia results for "${query}".`;
  return hits
    .map((h, i) => `${i + 1}. ${h.title} — ${stripHtml(h.snippet || "")}`)
    .join("\n");
}

async function readWikipedia(title) {
  const url =
    "https://en.wikipedia.org/w/api.php?action=query&prop=extracts&explaintext=1&redirects=1&format=json&origin=*&titles=" +
    encodeURIComponent(title);
  const res = await withTimeout(fetch(url), 20_000);
  if (!res.ok) throw new Error(`wikipedia read ${res.status}`);
  const json = await res.json();
  const pages = Object.values(json.query?.pages || {});
  const page = pages.find((p) => p.extract);
  if (!page) return `No article text for "${title}".`;
  return page.extract.slice(0, 4000);
}

const PROXIES = [
  (u) => `https://api.allorigins.win/raw?url=${encodeURIComponent(u)}`,
  (u) => `https://api.codetabs.com/v1/proxy?quest=${encodeURIComponent(u)}`,
  (u) => `https://api.allorigins.win/get?url=${encodeURIComponent(u)}`,
];

async function fetchPage(url) {
  if (!/^https?:\/\//i.test(url)) url = "https://" + url;
  for (const make of PROXIES) {
    try {
      const res = await withTimeout(fetch(make(url)), 25_000);
      if (!res.ok) continue;
      let text = await res.text();
      if (text.trim().startsWith("{")) {
        try {
          const wrapped = JSON.parse(text);
          text = wrapped.contents || text;
        } catch {
          /* not wrapped */
        }
      }
      if (text.includes("<html") || text.includes("<body")) text = stripHtml(text);
      text = text.replace(/\s+/g, " ").trim();
      if (text.length > 80) return text.slice(0, 3500);
    } catch {
      continue;
    }
  }
  return `Could not fetch ${url} (blocked or proxy down). Try search_wikipedia instead.`;
}

function calculate(expression) {
  if (!/^[\d\s+\-*/().,%^]+$/.test(expression)) return "Only arithmetic is allowed.";
  try {
    const value = Function(`"use strict"; return (${expression.replace(/\^/g, "**")})`)();
    return Number.isFinite(value) ? String(value) : "not a number";
  } catch {
    return "invalid expression";
  }
}

async function runTool(name, input) {
  const tool = name.toLowerCase().replace(/[^a-z_]/g, "");
  const arg = input.replace(/^["'`]|["'`]$/g, "").trim();
  switch (tool) {
    case "search_wikipedia":
    case "wikipedia_search":
    case "search":
      return searchWikipedia(arg);
    case "read_wikipedia":
    case "wikipedia":
    case "read_page":
      return readWikipedia(arg);
    case "fetch_url":
    case "visit_webpage":
    case "open_url":
      return fetchPage(arg);
    case "calculate":
    case "calculator":
      return calculate(arg);
    default:
      return `Unknown tool "${name}". Use search_wikipedia, read_wikipedia, fetch_url or calculate.`;
  }
}

// ---------------------------------------------------------------- agent loop

function cleanAnswer(raw) {
  let a = (raw || "").trim().split("\n")[0].trim();
  a = a.replace(/^(final answer|answer)\s*[:\-]\s*/i, "");
  a = a.replace(/^["'`]+|["'`]+$/g, "");
  a = a.replace(/[.;]+$/, "");
  return a.trim() || "UNKNOWN";
}

async function preflight() {
  log("Checking key, base URL and model…");
  try {
    const reply = await chat([
      { role: "system", content: "Reply with exactly: OK" },
      { role: "user", content: "ping" },
    ]);
    log(`Provider OK — replied "${reply.slice(0, 40)}"`, "obs");
  } catch (err) {
    log(`Preflight failed: ${err.message}`, "err");
    if (/model|404|retired|not found/i.test(err.message)) {
      log("The model id is retired or unknown — loading the list of models your key can use…", "warn");
      await loadModels();
      log("Pick a model from the dropdown, then press Run again.", "warn");
    }
    if (/api key|401|invalid.*key/i.test(err.message)) {
      log("The key was rejected. Gemini keys look like AIza… and come from aistudio.google.com/apikey.", "warn");
      log("Check that the provider dropdown matches the key: Google Gemini ↔ Gemini key, Groq ↔ gsk_…", "warn");
    }
    if (/credit|quota|402/i.test(err.message)) {
      log("No credits on this key. Use a free Groq/Gemini key or add credit.", "warn");
    }
    throw err;
  }
}

async function answerQuestion(question, onStep) {
  let transcript = `QUESTION:\n${question}\n\nTRANSCRIPT:\n`;
  const started = Date.now();

  for (let step = 1; step <= MAX_STEPS; step++) {
    if (Date.now() - started > QUESTION_TIMEOUT_MS) return "TIMEOUT";

    // Keep the prompt bounded for small context windows.
    if (transcript.length > 14_000) {
      const cut = transcript.indexOf("Observation:", 2_000);
      if (cut > 0) transcript = transcript.slice(0, 200) + "…\n" + transcript.slice(cut);
    }

    const reply = await chat([
      { role: "system", content: SYSTEM },
      { role: "user", content: transcript + "Thought:" },
    ]);

    const final = reply.match(/final answer\s*:\s*([\s\S]+)/i);
    if (final) {
      const answer = cleanAnswer(final[1]);
      onStep(`✔ ${answer}`, "obs");
      return answer;
    }

    const action = reply.match(/action\s*:\s*([A-Za-z_]+)/i);
    const input = reply.match(/action input\s*:\s*([\s\S]*)/i);
    if (!action) {
      transcript += `Assistant: ${reply.slice(0, 400)}\nObservation: Reply with "Thought/Action/Action Input" or "Final Answer:".\n`;
      continue;
    }

    const name = action[1];
    const arg = (input?.[1] || "").trim().split("\n")[0];
    onStep(`→ ${name}(${arg.slice(0, 90)})`, "step");

    let observation;
    try {
      observation = await runTool(name, arg);
    } catch (err) {
      observation = `Tool error: ${err.message}`;
    }
    observation = String(observation).slice(0, 3000);

    transcript += `Assistant: ${reply.slice(0, 300)}\nObservation: ${observation}\n\n`;
  }

  // Out of steps: ask once for a best-effort answer.
  const forced = await chat([
    { role: "system", content: "Answer in one short line. No preamble." },
    { role: "user", content: `${transcript}\n\nBased on the transcript, give the single most likely answer.` },
  ]);
  return cleanAnswer(forced);
}

// ---------------------------------------------------------------- run flow

function renderQuestions() {
  const ol = $("questions");
  ol.innerHTML = "";
  state.questions.forEach((q, i) => {
    const li = document.createElement("li");
    li.id = `q-${i}`;
    li.innerHTML = `<span class="idx">${i + 1}</span><div><div class="q"></div><div class="a"></div></div>`;
    li.querySelector(".q").textContent = q.question;
    ol.appendChild(li);
  });
}

function setQuestionState(i, cls, answer) {
  const li = $(`q-${i}`);
  if (!li) return;
  li.classList.remove("running", "done", "failed");
  if (cls) li.classList.add(cls);
  li.querySelector(".a").textContent = answer ? `= ${answer}` : "";
}

async function startRun() {
  const username = $("username").value.trim();
  const dryRun = $("dryRun").checked;
  if (!username && !dryRun) {
    log("Enter your Hugging Face username first — it must match the account.", "err");
    $("progress").textContent = "missing username";
    return;
  }
  if (!$("apiKey").value.trim()) {
    log("Paste an API key first (Groq, Gemini, OpenRouter…).", "err");
    $("progress").textContent = "missing API key";
    return;
  }

  state.running = true;
  state.cancelled = false;
  state.answers = $("resume").checked ? loadSaved() : {};
  $("start").disabled = true;
  $("stop").disabled = false;
  $("scoreBox").classList.add("hidden");
  $("log").textContent = "";
  $("progress").textContent = "starting…";

  try {
    await preflight();
  } catch {
    resetButtons();
    return;
  }

  try {
    log("Fetching official questions…");
    const res = await fetch(`${GRADER}/questions`);
    if (!res.ok) throw new Error(`grader ${res.status}`);
    state.questions = await res.json();
  } catch (err) {
    log(`Cannot fetch questions: ${err.message}`, "err");
    resetButtons();
    return;
  }

  const limit = Math.min(Number($("limit").value) || 20, state.questions.length);
  state.questions = state.questions.slice(0, limit);
  renderQuestions();

  const total = state.questions.length;
  const failed = [];

  async function solve(i) {
    const q = state.questions[i];
    if (state.answers[q.task_id]) {
      setQuestionState(i, "done", state.answers[q.task_id]);
      return true;
    }
    $("progress").textContent = `${i + 1} / ${total}`;
    $("barFill").style.width = `${(i / total) * 100}%`;
    setQuestionState(i, "running");
    log(`\n[${i + 1}/${total}] ${q.question.slice(0, 120)}…`);
    try {
      const answer = await answerQuestion(q.question, (msg, cls) => log(msg, cls));
      state.answers[q.task_id] = answer;
      saveAnswers();
      setQuestionState(i, "done", answer);
      return true;
    } catch (err) {
      log(`Question failed: ${err.message}`, "err");
      if (err.fatal) {
        log("Stopping: the provider rejected the key or you are out of credits.", "err");
        state.cancelled = true;
      }
      setQuestionState(i, "failed", "AGENT ERROR");
      return false;
    }
  }

  for (let i = 0; i < total; i++) {
    if (state.cancelled) break;
    if (!(await solve(i))) failed.push(i);
  }

  if (failed.length && !state.cancelled) {
    log(`\n${failed.length} question(s) hit a limit. Pausing 45 s, then retrying them at a slower pace…`, "warn");
    $("progress").textContent = "retrying failed questions…";
    await sleep(45000);
    for (const i of failed) {
      if (state.cancelled) break;
      if (state.answers[state.questions[i].task_id]) continue;
      await solve(i);
    }
  }

  const payload = state.questions.map((q) => ({
    task_id: q.task_id,
    submitted_answer: state.answers[q.task_id] || "AGENT ERROR",
  }));

  const missing = payload.filter((p) => p.submitted_answer === "AGENT ERROR").length;
  if (missing) {
    log(
      `${missing} question(s) still unanswered. Press Run again with "resume" on — only those will be retried.`,
      "warn"
    );
  }

  $("barFill").style.width = "100%";
  $("progress").textContent = state.cancelled ? "stopped" : "finished";
  resetButtons();

  if (state.cancelled && !dryRun) {
    log("Stopped early — answers are saved locally, nothing was submitted.", "warn");
    return;
  }

  if (dryRun) {
    showScore(`Dry run — ${payload.length} answers, not submitted.`, false);
    return;
  }

  log(`\nSubmitting ${payload.length} answers as ${username}…`);
  try {
    const res = await fetch(`${GRADER}/submit`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, agent_code: SPACE_URL, answers: payload }),
    });
    const text = await res.text();
    if (!res.ok) throw new Error(`${res.status} ${text.slice(0, 300)}`);
    const result = JSON.parse(text);
    const score = Number(result.score ?? 0);
    showScore(
      `Score: ${result.score}% (${result.correct_count ?? "?"}/${result.total_attempted ?? "?"} correct) — ${result.message || ""}`,
      score >= 30
    );
    if (score >= 30) {
      log(
        "Passed. Open https://huggingface.co/spaces/agents-course/Unit4-Final-Certificate and request the certificate.",
        "obs"
      );
    }
  } catch (err) {
    log(`Submission failed: ${err.message}`, "err");
  }
}

function showScore(text, pass) {
  const box = $("scoreBox");
  box.className = `score ${pass ? "pass" : "fail"}`;
  box.innerHTML = `<b>${text}</b>`;
}

function resetButtons() {
  state.running = false;
  $("start").disabled = false;
  $("stop").disabled = true;
}

// ---------------------------------------------------------------- wiring

$("provider").addEventListener("change", (e) => {
  applyProvider(e.target.value);
  if ($("apiKey").value.trim()) loadModels();
});
$("loadModels").addEventListener("click", loadModels);
$("model").addEventListener("change", () => { $("modelCustom").value = ""; });
$("start").addEventListener("click", startRun);
$("stop").addEventListener("click", () => {
  state.cancelled = true;
  log("Stopping after the current question…", "warn");
});

applyProvider("groq");

// Prefill the username if the page is opened from a known Space owner.
const savedName = localStorage.getItem("gaia-static-username");
if (savedName) $("username").value = savedName;
$("username").addEventListener("change", (e) => localStorage.setItem("gaia-static-username", e.target.value));
