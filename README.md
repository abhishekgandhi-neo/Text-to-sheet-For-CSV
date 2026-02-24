# AI Sheet Query System

[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Built by NEO](https://img.shields.io/badge/built%20by-NEO-black.svg)](https://marketplace.visualstudio.com/items?itemName=NeoResearchInc.heyneo)

An agentic AI system for querying, manipulating, and analyzing spreadsheet data through natural language — built on a multi-step reasoning engine that routes every request to the most appropriate action automatically.

Upload a CSV or Excel file, ask anything in plain English, and the system decides whether to query the sheet, run pandas operations, search the web, or combine all three — then explains the result conversationally.

---

## Why This Project Stands Out

Most open-source tools in this space (like [PandasAI](https://github.com/sinaptik-ai/pandas-ai), [Chat-With-Excel](https://github.com/Anil-matcha/Chat-With-Excel), [Robby-chatbot](https://github.com/yvann-ba/Robby-chatbot), or [CSV-NLQ-Tool](https://github.com/dmeldrum6/CSV-NLQ-Tool)) follow a simple pattern: take user input → generate code or SQL → execute → show result. They work, but they break on edge cases, rely heavily on LangChain abstractions, and can't reach outside the file you uploaded.

This project takes a fundamentally different approach:

| Capability | Most OSS Tools | This Project |
|---|---|---|
| Natural language querying | Yes | Yes |
| Pandas CRUD + math operations | Partial | Full support |
| Intelligent query routing | No | Yes — 4-way agentic router |
| Web search for external context | No | Yes — DuckDuckGo integrated |
| Hybrid sheet + web responses | No | Yes |
| Syntax self-correction via web | No | Yes — refines code before execution |
| Conversational result summaries | No | Yes — Gemini-style explanations |
| LangChain dependency | Required | Not needed — direct API calls |
| Real-time manual data editing | No | Yes — live data editor in UI |
| Model flexibility | OpenAI only (mostly) | Any model via OpenRouter |

### What Makes It Different

**1. Agentic Query Router**
Every query is first classified into one of four actions — `sheet_query`, `sheet_action`, `web_search`, or `hybrid_response` — based on the actual schema and content of your file. No other lightweight open-source tool does this routing step.

**2. Web-Augmented Pandas Execution**
Before executing pandas code, the engine searches the web for the correct syntax for the specific operation requested. It then refines the generated code against real documentation examples before running it. This drastically reduces hallucinated or incorrect pandas expressions.

**3. Hybrid Responses**
When a query needs both your file's data *and* external knowledge (e.g., *"How does our Q3 revenue compare to industry benchmarks?"*), the system combines both sources into a single coherent answer. No other similar project supports this.

**4. No Heavy Framework Lock-in**
Projects like PandasAI and Robby-chatbot require LangChain as a core dependency, which adds significant overhead, abstraction complexity, and version fragility. This project uses direct OpenAI-compatible API calls — lighter, faster, and easier to extend.

**5. Conversational Summaries**
Instead of dumping raw output, every action produces a natural language explanation of what was done, what changed, and what the result means — similar to how Gemini explains its reasoning.

---

## Features

- Upload CSV or Excel files and preview/edit data in real time
- Ask anything: filter, sort, aggregate, add/delete rows, compute statistics
- Automatic web search when the query needs external knowledge
- Self-correcting pandas code generation with web-sourced syntax validation
- Streaming chat interface with full conversation history
- Sidebar API key input — no hardcoded credentials required

---

## Getting Started

### Prerequisites

- Python 3.12+
- An [OpenRouter](https://openrouter.ai/) API key (free tier available)

### Installation

**1. Clone the repository**

```bash
git clone https://github.com/your-username/queryToExcel.git
cd queryToExcel
```

**2. Create and activate a virtual environment**

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

**3. Install dependencies**

```bash
pip install -r requirements.txt
```

**4. Configure environment variables**

Create a `.env` file in the project root:

```env
OPENROUTER_API_KEY=your_key_here
```

> You can also enter the API key directly in the app's sidebar at runtime without needing a `.env` file.

**5. Run the app**

```bash
streamlit run src/app.py
```

Open `http://localhost:8501` in your browser. Upload a file from the sidebar and start querying.

---

## Example Queries

Once a file is loaded, you can ask things like:

- *"What is the total revenue for Q3?"*
- *"Delete all rows where status is 'pending'"*
- *"Add a new column 'profit_margin' as revenue minus cost divided by revenue"*
- *"Which product had the highest average sales last year?"*
- *"How does our growth rate compare to industry standards?"* ← triggers hybrid web + sheet response

---

## Built with NEO

This project was built using **[NEO](https://heyneo.so/)** — an autonomous ML Engineer VS Code extension by NeoResearchInc. Install it from the [VS Code Marketplace](https://marketplace.visualstudio.com/items?itemName=NeoResearchInc.heyneo), open this repo, and describe what you want to build — NEO handles the rest.

---

## Stack

| Layer | Tech |
|---|---|
| UI | Streamlit |
| AI Backend | OpenRouter (GPT-4.1-mini) |
| Data | Pandas |
| Web Search | DuckDuckGo Search |
| Config | python-dotenv |
