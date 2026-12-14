"""Local HTTP entry point. Run with uvicorn nova.api:app."""
from nova.app_factory import ChatRequest, ChatResponse, create_app

app = create_app()
