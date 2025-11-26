"""
Bedtime Story Teller Application with MCP
A child-friendly bedtime story application using local LLM (Ollama/Mistral)
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
import httpx

from database import Base, engine
from routers import auth, stories, llm
from config import OLLAMA_BASE_URL, OLLAMA_MODEL


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Create database tables
    Base.metadata.create_all(bind=engine)
    yield
    # Shutdown: (nothing needed for now)


# Create FastAPI app
app = FastAPI(
    title="Bedtime Story Teller",
    description="A magical bedtime story application for children",
    version="1.0.0",
    lifespan=lifespan
)

# Include routers
app.include_router(auth.router)
app.include_router(stories.router)
app.include_router(stories.conversation_router)
app.include_router(llm.router)
app.include_router(llm.mcp_router)


@app.get("/")
async def root():
    """Welcome endpoint"""
    return {
        "status": "online",
        "service": "Bedtime Story Teller",
        "message": "Welcome to your magical bedtime story app! 🌙✨",
        "ollama_url": OLLAMA_BASE_URL,
        "model": OLLAMA_MODEL
    }


@app.get("/health")
async def health():
    """Health check with Ollama connection test"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=5.0)
            if response.status_code == 200:
                return {
                    "status": "healthy",
                    "ollama_connected": True,
                    "model": OLLAMA_MODEL
                }
            else:
                return {
                    "status": "unhealthy",
                    "ollama_connected": False,
                    "error": f"Ollama returned status {response.status_code}"
                }
    except Exception as e:
        return {
            "status": "unhealthy",
            "ollama_connected": False,
            "error": str(e)
        }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
