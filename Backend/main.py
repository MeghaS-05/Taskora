from fastapi import FastAPI

app = FastAPI(
    title="Taskora API",
    description="AI-powered project management platform",
    version="1.0.0"
)

@app.get("/")
def home():
    return{
        "message":"Welcome to Taskora API!",
        "status":"running"
    }

@app.get("/health")
def health_check():
    return{
        "status":"healthy"
    }