from fastapi import FastAPI #reaches fastapi package and pulls out FastApi class
from routers import health #importing health.py as an object
from routers import pdf

app = FastAPI(title="RAG Paper Q&A", version="0.1.0") #calling FastApi class as a constructor and storing in variable, app. title and version are Metadata.

app.include_router(health.router) #in health find a variable, router

app.include_router(pdf.router)
