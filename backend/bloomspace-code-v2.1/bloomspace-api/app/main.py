from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.routers import auth, internship, work

app = FastAPI(title="BloomSpace API")

# Lets the React app (a different address) talk to this API and send the login cookie.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.client_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(auth.router)
app.include_router(internship.router)
app.include_router(work.router)

@app.get("/health")
def health():
    return {"status": "ok"}
