from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
from app.api.routes import router  

app = FastAPI(
    title="AI Code Explainer API",
    description="API for AI-powered code explanation and visualization",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api/v1")

@app.on_event("startup")
async def startup_event():
    print("🚀 AI Code Explainer API is running!")
    print("📚 Available endpoints:")
    print("   - POST /api/v1/code/analyze")
    print("   - POST /api/v1/code/explain")
    print("   - POST /api/v1/code/detect-errors")
    print("   - POST /api/v1/code/visualize")
    print("   - GET  /api/v1/health")

if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)