# Project Decisions: RAG Paper Q&A

These are my running notes on why I built things the way I did.
Just the decisions and the reasoning behind them,
so future-me and anyone reading this code understands the thinking.


## 001: Virtual Environment

I created a virtual environment before installing anything.

The reason is simple: without it, every package goes into my global 
Python installation, which is shared across every project on my machine. 

That becomes a problem the moment two projects need different versions of the same package. A virtual environment scopes everything to this project only — nothing leaks in or out.

`python -m venv venv` creates it.

`venv\Scripts\Activate.ps1` activates it in the current terminal session.

The `(venv)` prefix in the terminal confirms it's active.


## 002: FastAPI + Uvicorn

I needed a web framework to handle HTTP requests in Python, and a server to actually run it.

I picked FastAPI over Flask because Flask is synchronous and bare, you build everything yourself. FastAPI validates incoming request data automatically, handles async out of the box, and generates interactive API docs at `/docs` for free. For an API-first project, that's the right tradeoff.

FastAPI is async-first, built on ASGI, the async version of the web 
server interface. `async def` works natively without workarounds. Flask was built on WSGI and is synchronous by default, adding async to Flask is an afterthought that requires extensions and workarounds.

I didn't use Django because Django is a full web framework built around templates, an ORM, and an admin panel. I'm building an API, not a web application. Django would be fighting me the whole way.

Uvicorn is the actual server, it opens port 8000, listens for 
connections, and hands requests to FastAPI. FastAPI alone can't receive a request. I need both.

## 003: App Instance in main.py

FastAPI is a class, a blueprint. To actually use it, I had to 
instantiate it:

`app = FastAPI(title="RAG Paper Q&A", version="0.1.0")`

This creates a live application object. Routes attach to this object, not to the class. Uvicorn also looks for this specific variable by name when starting the server: that's what `uvicorn main:app` means.

## 004: Router Separation

I could have defined all endpoints directly in main.py. I didn't because that file would become unmanageable within days.

Instead, each group of related endpoints lives in its own file inside `routers/`. The `main.py` just imports them and plugs them in with `app.include_router()`. One line per router, that's it.

This is the Single Responsibility Principle in practice (Separation of concerns).
main.py has one job: assemble and launch. Each router file owns its own domain completely.

## 005: Health Check Endpoint

I built a health check endpoint before anything else.

Every production API has one. It's a simple GET request to `/health` 
that returns `{"status": "ok"}`, no business logic, no database calls. 

The reason it exists: deployment platforms ping this endpoint to confirm the server is alive. CI/CD pipelines hit it after deployment to verify the build succeeded. When debugging, it's the first thing you check: if this responds, the server is running and the problem is elsewhere.

Building it first also served a purpose here: it lets me verify the 
entire request/response cycle works before adding any real complexity.

## 006: APIRouter for health.py

I used `APIRouter` instead of defining the health endpoint directly 
on the `app` object in main.py.

I could have written `@app.get("/health")` in main.py and it would work. 
But that would mean every new endpoint goes into main.py, which defeats the separation of concerns decision I already made in 004.

`APIRouter` lets me define a group of endpoints in their own file and plug the whole group into the app with one line. The pattern stays consistent as the project grows.

## 007: --reload Flag in Development

I ran the server with `uvicorn main:app --reload` instead of 
`uvicorn main:app`.

Without `--reload`, the server loads my code once into memory when it starts. Any change I make to a file after that is invisible to the running server, I'd have to manually stop and restart it every single time. During development, that's every few minutes.

`--reload` tells Uvicorn to watch the project files and automatically restart the server the moment it detects a saved change. I fixed a bug in main.py, saved the file, and the server restarted on its own without me touching the terminal.

This is a development-only flag. In production, you never want your 
live server restarting because a file changed on disk.

## 008: requirements.txt and .gitignore

I created requirements.txt by running `pip freeze > requirements.txt`. 

Anyone who clones this repo can recreate the exact same environment with one command: `pip install -r requirements.txt`. Every package, every exact version, captured.

This is also why venv/ doesn't need to go to GitHub, it's just downloaded packages. requirements.txt already has everything needed to rebuild it. Pushing venv/ would bloat the repo with thousands of auto-generated files for no reason.

The other two gitignore entries:
`__pycache__/` and `*.pyc`: Python compiles your code to bytecode for faster execution and stores it here. Auto-generated machine-specific, meaningless to anyone reading the code on GitHub.
`.env`: will hold secret API keys later. This must never be committed. Ever. Keys on GitHub get scraped by bots within minutes.

## 009: Chunking Strategy

I split extracted PDF text into overlapping chunks rather than sending the full document to the LLM because LLM has a context window, a hard limit on how many tokens (roughly words) it can process in single request. GPT-4 for example has a limit of around 128,000 tokens. A research paper can range upto 50-100 pages. If entire paper is sent at once, it might hit the limit and even if not, there is alot of irrelevant text. Chunking allows LLM to get focused, with a better and cheaper answer.

Another aspect of chunking matters, which is overlapping. To ensure no information is lost at boundaries of the chunks, overlap is neccessary. If I split a document into clean non-overlapping chunks, a sentence that falls at the boundary between two chunks gets cut in half. Neither chunk has the complete thought. So chunks overlap slightly, the end of chunk 1 repeats at the start of chunk 2.

## 010: PyMuPDF for PDF Text Extraction

To extract raw text from uploaded PDFs, I'm using PyMuPDF (imported as `fitz`). 

It's fast, handles complex real-world PDF layouts well, multi-column formats, embedded fonts, mixed content and is widely used in production systems.

I didn't use PyPDF2 because it struggles with complex layouts and often extracts garbled or incomplete text from anything beyond simple single-column documents. It's largely unmaintained at this point.

I didn't use pdfplumber because it's built for structured data extraction such as tables, forms, precise positioning. That's useful for financial documents or spreadsheet-style PDFs, but overkill and slower for research papers where we just need clean continuous text.

PyMuPDF gives the best balance of speed, accuracy, and simplicity for our use case.

## 011: Async Functions for File Upload

Reading a file upload is I/O, the server has to wait for data to arrive over the network. With a regular `def` function, the entire server freezes during that wait. With `async def`, FastAPI can pause the function at the `await` point, handle other incoming requests, and resume when the file finishes uploading.

In a real API with many concurrent users, blocking the server on every file upload would make it unusable. Async I/O is the correct pattern whenever you're waiting on network or disk operations.