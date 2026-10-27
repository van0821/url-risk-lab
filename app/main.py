from fastapi import FastAPI

app = FastAPI(title="URL Risk Lab", version="0.1.0")

@app.get("/health")
def health_check():
    return {"status": "ok"}

@app.get("/api/ping")
def ping():
    return {"message": "pong"}