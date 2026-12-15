# scopus-langgraph-agent

[![tests](https://github.com/svetlaverma-dev/scopus-langgraph-agent/actions/workflows/tests.yml/badge.svg)](https://github.com/svetlaverma-dev/scopus-langgraph-agent/actions/workflows/tests.yml)

**▶ Live demo: [scopus-agent-demo.streamlit.app](https://scopus-agent-demo.streamlit.app)** (access code available on request via [LinkedIn](https://www.linkedin.com/in/svetla-verma-77b6a03/)). The hosted app runs in [demo mode](#how-does-demo-mode-work): Claude writes each Scopus query live, but the search results are synthetic.

A conversational AI agent for intelligent search over research literature. Ask a question in plain English, such as *"What are the most cited UK cancer papers since 2020?"*, and the agent turns it into a Scopus Advanced Search query, runs it through an MCP server and answers with cited results from live data.

## Contents

- [Data use and licensing](#data-use-and-licensing)
- [Guardrails](#guardrails)
- [What it is](#what-it-is)
- [Why it was built](#why-it-was-built)
- [Quick start](#quick-start)
- [How the layers fit together](#how-the-layers-fit-together)
- [How does Demo mode work](#how-does-demo-mode-work)
- [Why LangGraph](#why-langgraph)
  - [Alternatives considered](#alternatives-considered)
- [Roadmap](#roadmap)
  - [1. Evals suite (in progress)](#1-evals-suite-in-progress)
  - [2. CI and observability (in progress)](#2-ci-and-observability-in-progress)
  - [3. Prompt-injection defence and groundedness](#3-prompt-injection-defence-and-groundedness)
  - [4. More tools and a web UI](#4-more-tools-and-a-web-ui)
  - [5. Vendor routing through an LLM gateway](#5-vendor-routing-through-an-llm-gateway)

## Data use and licensing

## Guardrails

The project's rules are enforced in layers, so that a single mistake can't leak data or break the agent. They're written down for people and coding agents in `CLAUDE.md`, and the important ones are also enforced in code or CI.

| Layer | Guardrail | Where | Protects against |
|---|---|---|---|
| **Safe defaults** | API keys and real Scopus responses are gitignored | `.gitignore` | Committing secrets or Elsevier data |
| | LangSmith tracing is off unless switched on explicitly | `.env.example` | Sending data to LangSmith by accident |
| | The hosted demo runs in demo mode | Streamlit Cloud settings | Showing real Scopus data publicly |
| **Runtime** | Tracing is forced off outside demo mode | `agent/graph.py` | Real Scopus data reaching LangSmith, even if tracing is switched on |
| | Access code and a question limit on the hosted demo | `streamlit_app.py` | Misuse and runaway LLM costs |
| **CI** | No `print` to stdout in `server/` | `scripts/check_guardrails.py` | Corrupting the MCP server's JSON-RPC messages, which travel over stdout |
| | `.env` and real Scopus fixtures are never tracked by Git | `scripts/check_guardrails.py` | Secrets or Elsevier data committed, even if `.gitignore` is bypassed |
| | Unit tests on Python 3.11 and 3.12 | `.github/workflows/tests.yml` | Regressions |
| | Tests and guardrail checks are required to merge a pull request | GitHub ruleset | Merging a change that fails any check above |
| **Model behaviour** | The system prompt limits searches to literature questions and answers to the tool results, with each paper cited | `agent/graph.py` | Unneeded searches and invented papers |
| | Evals check the queries the model writes | `evals/` | Query quality dropping after a prompt or model change |
| **Guidance** | Project rules for contributors and coding agents | `CLAUDE.md` | Rules broken because nobody knew about them |

Known gaps:

- The secrets check looks at file names only, so a key pasted into source code wouldn't be caught. GitHub secret scanning or a tool such as gitleaks would cover this.
- Evals run on demand rather than on every change, since each run calls a paid LLM.
- Prompt-injection defence and a groundedness check are planned (see [Roadmap](#3-prompt-injection-defence-and-groundedness)).

Scopus data belongs to Elsevier and is used under [Elsevier's API terms](https://dev.elsevier.com/policy.html). This project handles it as follows:

- **The hosted demo returns synthetic results only.** It runs in [demo mode](#how-does-demo-mode-work), so no Scopus data is shown, stored or shared through it. Claude still writes a real Scopus query for each question, and the app shows it.
- **Real results are only available locally,** when you run the agent with your own Scopus API key. They're shown to you in your terminal or browser, and passed to the LLM you've configured (Claude by default, or an OpenAI model if you choose one) so it can write its answer.

- **No Scopus data is committed to this repository.** The tests use synthetic fixtures, and any real API responses saved during development stay on the developer's machine and are excluded by `.gitignore`.

## What it is

The agent combines several capabilities:

- **Conversational AI.** You talk to it in natural language, and it keeps context across turns, so follow-ups like *"Which of those are original research?"* work.
- **Intelligent, agentic search.** Claude, orchestrated by LangGraph, decides when to search, writes the Scopus query itself, reads the results, and refines or corrects the query (for example, after a syntax error) before answering.
- **Grounded answers.** Answers come from Scopus results, not the model's memory. Each paper is cited with its title, first author, year and DOI.

## Why it was built

[Scopus](https://www.elsevier.com/products/scopus) is Elsevier's abstract and citation database, curated by independent subject matter experts, with more than 100 million records according to Elsevier. Getting precise answers from it means knowing its [Advanced Search syntax](https://dev.elsevier.com/sc_search_tips.html), such as `TITLE-ABS-KEY(...)`, `AFFILCOUNTRY(...)` and `PUBYEAR > ...`. This project explores how an AI agent can remove that barrier, so anyone can query complex data sources in plain language.

Elsevier offers [Scopus AI](https://www.elsevier.com/products/scopus/scopus-ai) as a commercial product for conversational search over Scopus. This project is an independent, open exploration of how such an agent is engineered, not an alternative to it.

It is also a hands-on exploration of how production-style agentic AI systems are put together:

- a layered architecture separating the API client, the tool layer and the agent
- tools exposed through the open **Model Context Protocol (MCP)**, so any MCP-compatible client can reuse them
- a model-agnostic agent built with **LangGraph**
- offline tests with synthetic fixtures, and care with third-party data licensing

## Quick start

Requires Python 3.11+, an Elsevier Scopus API key (from the [Elsevier Developer Portal](https://dev.elsevier.com)) and an Anthropic API key (from the [Anthropic Console](https://console.anthropic.com)).

To use OpenAI models, you also need an OpenAI API key (from the [OpenAI Platform](https://platform.openai.com)).

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env   # then fill in your Scopus and Anthropic API keys
```

The agent uses Claude Sonnet 5.5 by default. To choose a different model, set `MODEL` in `.env` as `provider:model`, e.g. `MODEL=anthropic:claude-haiku-5-5` or `MODEL=openai:<model-id>`. The supported providers are `anthropic` and `openai`; OpenAI models also need `OPENAI_API_KEY`. Leave `MODEL` empty to use the default.

Run the agent:

```bash
python -m agent.graph
```

Then ask a question, e.g. `What are the most cited UK cancer papers since 2020?`. Each Scopus query the agent writes is printed as a `[tool]` line before its answer. Type `quit` to exit.

Or run the web chat app, built with [Streamlit](https://streamlit.io):

```bash
streamlit run streamlit_app.py
```

It opens in your browser at `http://localhost:8501`. Each answer shows the Scopus query the agent wrote, and follow-up questions keep the conversation's context. Press `Ctrl+C` in the terminal to stop it.

To try either version without a Scopus API key, add `DEMO_MODE=1` in front of the command, e.g. `DEMO_MODE=1 streamlit run streamlit_app.py`. Search results are then synthetic (see [How does Demo mode work](#how-does-demo-mode-work)).

Run the tests (offline, using saved fixtures):

```bash
pytest -v
```

## How the layers fit together

```
User (chat UI)
   │  "Most cited UK cancer papers since 2020"
   ▼
LangGraph agent (agent/)          ← Claude via langchain-anthropic
   │  decides which tool to call and writes the Scopus query string
   ▼
MCP server (server/)              ← mcp SDK; tools exposed via langchain-mcp-adapters
   │  search_scopus(query='TITLE-ABS-KEY(cancer) AND AFFILCOUNTRY("United Kingdom") AND PUBYEAR > 2019', sort='-citedby-count')
   ▼
ScopusClient (server/scopus_client.py)
   │
   ▼
Elsevier Scopus API
```

1. **Scopus client** (`server/scopus_client.py`): handles authentication, endpoints, quota and errors for the Scopus API.
2. **MCP server** (`server/`): exposes the client methods as MCP tools. Each tool's description explains Scopus query syntax so the LLM can call it correctly.
3. **LangGraph agent** (`agent/`): Claude turns the user's question into Scopus Advanced Search syntax, calls the tools, refines the query if needed and summarises the results.
4. **Chat front end**: passes the user's questions to the agent and shows its answers. There are two: a terminal chat loop (`python -m agent.graph`) and a Streamlit web app (`streamlit_app.py`).

## How does Demo mode work

Demo mode lets you try the agent without a Scopus API key, and without showing any Elsevier data. Run it with:

```bash
DEMO_MODE=1 python -m agent.graph
```

Only the last step changes. Claude still writes a real Scopus query, and the agent still calls the MCP server's `search_scopus` tool. Instead of calling the Scopus API, the tool returns synthetic papers from `server/demo_data.py`:

```
                        Normal mode                      Demo mode (DEMO_MODE=1)
                        ───────────                      ───────────────────────
User question               │                                  │
                            ▼                                  ▼
LangGraph agent (Claude)  writes the query                writes the query        ← real
                            │                                  │
                            ▼  tools/call over stdio           ▼  tools/call over stdio
MCP server: search_scopus   │                                  │                  ← real
                            ▼                                  ▼
                       ScopusClient                       demo_search()           ← the switch
                            │                             (synthetic papers)
                            ▼
                    Elsevier Scopus API                   (not contacted)
```

1. Claude turns the question into a Scopus Advanced Search query.
2. LangGraph sends a `tools/call` request to the MCP server over stdio, the same as in normal mode.
3. `search_scopus` sees `DEMO_MODE=1` and returns `demo_search(...)` instead of calling `ScopusClient`.
4. The results go back to the agent through MCP, and Claude answers from them.

The switch sits inside the MCP tool, so the tool's name, description and arguments are identical in both modes. Claude therefore writes its queries exactly as it would in normal mode, and every layer except the Scopus API still runs.

The synthetic papers use the query's topic, its `PUBYEAR >` year and the requested count and sort order. Everything else is fixed. They're labelled to make clear they aren't real: each title starts with `[Demo] Synthetic study`, and each DOI uses the reserved test prefix `10.5555`. Other filters, such as `AFFILCOUNTRY` or `DOCTYPE`, don't change the results.

Demo mode also keeps the demo working when the Scopus API is unavailable, for example during an outage, or when the API key has expired or its quota has run out. An Anthropic API key is still needed, since Claude does the reasoning.


## Why LangGraph

The agent layer is built with [LangGraph](https://github.com/langchain-ai/langgraph) for these reasons:

- **Explicit control flow.** The agent loop is written out as nodes (call the model, run tools) and edges, so every step is visible and easy to extend, for example with query validation, abstract fetching or a human approval step.
- **Model-agnostic.** Claude is used via `langchain-anthropic`, and switching provider means changing the model class plus its package and API key. The graph, tools and MCP connection stay the same. Each model still needs evaluating, since query-writing quality and prompt behaviour vary.
- **MCP support.** `langchain-mcp-adapters` loads the MCP server's tools as agent tools.
- **State and memory built in.** Follow-up questions, checkpoints and resumable conversations come with the framework.
- **Observability.** LangSmith traces each step, which helps with debugging and evals.

Trade-offs accepted: a steeper learning curve and more boilerplate than simpler frameworks, plus APIs that change fairly often.

Vendor lock-in is limited to the agent layer either way: the MCP server and Scopus client work with any MCP client.

### Alternatives considered

| Option | Why not chosen |
|---|---|
| Claude Desktop / Claude Code | No custom agent code needed (they can use the MCP server directly), but they only run Claude and the agent can't be customised or evaluated in code |
| Claude Agent SDK / Anthropic SDK | Simple and well suited to Claude, but tied to Claude models |
| Pydantic AI | Simple, type-safe and model-agnostic, but has less mature orchestration for complex multi-step flows |
| LlamaIndex | Strongest for retrieval over your own documents (RAG), which this project doesn't need yet, since its data comes from a live API |
| CrewAI | Designed for teams of cooperating agents; less control and more overhead than a single agent with tools needs |

## Roadmap

The phases are ordered so that each one builds on the last. Evals and observability come first because they make every later change measurable.

### 1. Evals suite (in progress)

Measure how well the agent turns natural-language questions into correct Scopus queries, so that changes to prompts, tool descriptions or models are judged by evidence rather than guesswork.

- A set of realistic questions, each with rules its query must satisfy: the right field codes (`AFFILCOUNTRY`, `AUTHLASTNAME`, `DOCTYPE`), correct year logic ("since 2020" means `PUBYEAR > 2019`), a suitable sort order ("most cited" or "recent"), and no search at all for off-topic questions.
- Rules match patterns rather than exact strings, so equally valid queries pass.
- Checks the agent's first tool call without calling Scopus, so a run uses no Scopus quota and one LLM call per question.
- Later: end-to-end evals that grade the final answers (for example, are all papers cited and relevant?), possibly using an LLM as a judge.

### 2. CI and observability (in progress)

- **Continuous integration:** done. A GitHub Actions workflow runs the test suite on Python 3.11 and 3.12 for every push to `main` and every pull request, with a status badge at the top of this README. Branch protection requires the tests and the guardrail checks to pass before a pull request can be merged.
- **Tracing with LangSmith:** record every agent run (each step, tool call and query, plus latency and token cost) for debugging, and to provide the cost and latency data that later phases depend on.

### 3. Prompt-injection defence and groundedness

- **Prompt-injection defence:** treat tool results (paper titles, abstracts) as untrusted data, so text inside them can't redirect the agent. Covered by dedicated eval cases.
- **Groundedness check:** verify that every paper cited in an answer actually appeared in the search results, so citations are never invented.

### 4. More tools and a web UI

- **New MCP tools:** `get_abstract` and `search_authors`, wrapping the Scopus client's existing abstract and author endpoints. They let the agent summarise papers, identify leading researchers, and retrieve complete affiliation data, which search results only partly include.
- **Web chat interface:** done, as a Streamlit app (see [Quick start](#quick-start)), with a [hosted demo](https://scopus-agent-demo.streamlit.app) on Streamlit Community Cloud (access code available on request). Still to come: a short demo recording in this README, so the agent can be seen without an access code.

### 5. Vendor routing through an LLM gateway

Add a second AI vendor alongside Anthropic and route each request between them by rules, turning the agent's model layer into an LLM gateway.

- **Fallback:** if one vendor fails (outage, rate limit or spend cap), the request automatically goes to the other.
- **Rule-based routing:** for example, simple questions go to a cheaper model and complex ones to a stronger model, or traffic is split between vendors for A/B comparison.
- Routing is decided once per conversation, to keep behaviour consistent across turns.
- The evals suite and tracing data compare vendors on query quality, cost and speed, so routing rules are based on measured results.
- The LangGraph graph, MCP server and tools stay unchanged. Only the model layer changes, which the model-agnostic design allows.
