import os
import sys
import uuid
import requests
import logging
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import SystemMessage, HumanMessage

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("waiter_agent")

app = FastAPI(title="Waiter Agent UI & API")

# Ensure API Key is set
if "GEMINI_API_KEY" not in os.environ:
    logger.error("GEMINI_API_KEY environment variable not set.")
    sys.exit(1)

# LangChain Setup
llm = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash",
    temperature=0.3
)

# Environment variables for service URLs (defaults for local dev, overridden by Docker Compose)
A2A_ENDPOINT = os.getenv("CHEF_URL", "http://127.0.0.1:8000/a2a/task")
EVENT_HUB_URL = os.getenv("EVENT_HUB_URL", "http://127.0.0.1:5000/publish")

class ChatRequest(BaseModel):
    message: str

def publish_event(source: str, target: str, action: str, details: str):
    """Publish an event to the Event Hub for the UI animations."""
    try:
        requests.post(EVENT_HUB_URL, json={
            "source": source,
            "target": target,
            "action": action,
            "details": details
        }, timeout=2)
    except Exception as e:
        logger.warning(f"Could not publish event: {e}")

def get_waiter_response(user_input: str) -> str:
    """Uses LangChain to process the user input and extract the order."""
    system_prompt = """
    You are a Waiter Agent in a restaurant. 
    A user will talk to you. Your job is to extract their food order.
    Return ONLY a concise task description that can be sent to the Chef Agent.
    For example: "Cook a burger and fries" or "Cook a salad".
    If they are just saying hi, just say "Hello! What would you like to order today?"
    """
    
    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=user_input)
    ]
    
    response = llm.invoke(messages)
    return response.content

@app.post("/api/chat")
def handle_chat(request: ChatRequest):
    user_input = request.message
    logger.info(f"User says: {user_input}")
    
    # 1. UI event: User talking to Waiter
    publish_event("user", "waiter", "Talks to Waiter", f"Message: {user_input}")
    
    # Process Waiter Task
    waiter_task = get_waiter_response(user_input)
    
    if "hello" in waiter_task.lower() or "what would you like" in waiter_task.lower():
        publish_event("waiter", "user", "Responds to User", waiter_task)
        return {"response": waiter_task}
        
    order_id = str(uuid.uuid4())[:8]
    
    a2a_payload = {
        "task": waiter_task,
        "sender": "Waiter Agent (LangChain)",
        "order_id": order_id
    }
    
    # 2. UI event: Waiter talking to Chef (A2A Request)
    publish_event("waiter", "chef", "A2A Request", f"Order: {waiter_task}")
    
    try:
        chef_response = requests.post(A2A_ENDPOINT, json=a2a_payload)
        chef_response.raise_for_status()
        data = chef_response.json()
        
        final_message = data.get('message')
        
        # 3. UI event: Chef responding to Waiter (A2A Response)
        # Note: Chef publishes its own internal events, Waiter only tracks this final response
        publish_event("chef", "waiter", "A2A Response", "Reply Received")
        
        # 4. UI event: Waiter telling user
        publish_event("waiter", "user", "Responds to User", final_message)
        
        return {"response": final_message}
        
    except requests.exceptions.RequestException as e:
        error_msg = f"Sorry, the kitchen is currently offline. ({str(e)})"
        publish_event("waiter", "user", "Responds to User", error_msg)
        return {"response": error_msg}

# Mount static files for the Web UI
# This MUST be done after API routes
app.mount("/", StaticFiles(directory="static", html=True), name="static")

if __name__ == "__main__":
    import uvicorn
    logger.info("Starting Waiter Agent Server on port 8080...")
    uvicorn.run(app, host="0.0.0.0", port=8080)
