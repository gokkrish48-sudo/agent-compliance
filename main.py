from fastapi import FastAPI
from langgraph.graph import StateGraph
import uvicorn

app = FastAPI(title="Agent Compliance API")

@app.get("/")
def read_root():
    return {"message": "Welcome to the Multi-Agent Compliance System"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8001)
