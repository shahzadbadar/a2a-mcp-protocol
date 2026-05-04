import asyncio
import json
import logging
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sse_starlette.sse import EventSourceResponse

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("event_hub")

app = FastAPI(title="A2A Event Hub")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

class AgentEvent(BaseModel):
    source: str
    target: str
    action: str
    details: str

# In-memory queue to broadcast to all connected clients
event_queue = asyncio.Queue()

@app.post("/publish")
async def publish_event(event: AgentEvent):
    """Agents call this to publish what they are doing."""
    logger.info(f"Event: {event.source} -> {event.target} [{event.action}]")
    await event_queue.put(event.model_dump())
    return {"status": "ok"}

@app.get("/stream")
async def stream_events(request: Request):
    """Web UI connects here to listen for events in real-time."""
    async def event_generator():
        while True:
            # If client disconnects, stop sending
            if await request.is_disconnected():
                break
                
            try:
                # Wait for an event
                event_data = await asyncio.wait_for(event_queue.get(), timeout=1.0)
                yield {"data": json.dumps(event_data)}
            except asyncio.TimeoutError:
                # Keep connection alive with empty comments if no events
                yield {"comment": "keep-alive"}

    return EventSourceResponse(event_generator())

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)
