import logging
import uvicorn
from fastapi import FastAPI
from webhook import router
from config import get_settings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
)

settings = get_settings()

app = FastAPI(
    title="WhatsApp Food Bot",
    description="Order food from Swiggy & Zomato via WhatsApp, powered by Claude + MCP",
    version="1.0.0",
)

app.include_router(router)


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=settings.port, reload=True)
