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

I picked FastAPI over Flask because Flask is synchronous and bare i.e., you build everything yourself. FastAPI validates incoming request data automatically, handles async out of the box, and generates interactive API docs at `/docs` for free. For an API-first project, that's the right tradeoff.

I didn't use Django because Django is a full web framework built around templates, an ORM, and an admin panel. I'm building an API, not a web application. Django would be fighting me the whole way.

Uvicorn is the actual server: it's what opens port 8000, listens for 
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