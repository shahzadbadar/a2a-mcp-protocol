import asyncio
import sys
import logging
from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel
from google import genai
from google.genai import types
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
import requests
import os

EVENT_HUB_URL = os.getenv("EVENT_HUB_URL", "http://127.0.0.1:5000/publish")

def publish_event(source: str, target: str, action: str, details: str):
    try:
        requests.post(EVENT_HUB_URL, json={
            "source": source,
            "target": target,
            "action": action,
            "details": details
        }, timeout=2)
    except Exception as e:
        logger.warning(f"Could not publish event: {e}")


# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("chef_agent")

app = FastAPI(title="Chef Agent A2A API")

# A2A Protocol Standardized Request Schema
class A2ARequest(BaseModel):
    task: str
    sender: str
    order_id: str

class A2AResponse(BaseModel):
    status: str
    message: str
    responder: str

# Google GenAI setup (ensure GEMINI_API_KEY is in environment)
try:
    ai_client = genai.Client()
except Exception as e:
    logger.error("Failed to initialize Google GenAI Client. Ensure GEMINI_API_KEY is set.")
    sys.exit(1)

# MCP Server connection parameters
server_params = StdioServerParameters(
    command="python",
    args=["mcp_server.py"],
    env=None
)

async def run_chef_task(task_description: str) -> str:
    """Connects to MCP, gathers tools, and uses Gemini to fulfill the task."""
    
    # 1. Connect to the Kitchen MCP Server using stdio
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            
            # 2. Discover available tools from the MCP server
            tools_response = await session.list_tools()
            available_tools = {tool.name: tool for tool in tools_response.tools}
            
            logger.info(f"Chef discovered MCP tools: {list(available_tools.keys())}")
            
            # 3. Create wrapper functions for Gemini to call the MCP tools asynchronously
            async def check_ingredient_stock(ingredient: str) -> str:
                logger.info(f"Chef calling MCP Tool: check_ingredient_stock({ingredient})")
                publish_event("chef", "kitchen", "Calls MCP Tool", f"check_ingredient_stock({ingredient})")
                result = await session.call_tool("check_ingredient_stock", arguments={"ingredient": ingredient})
                return result.content[0].text if result.content else "No result"

            async def start_cooking(order_id: str, dish_name: str) -> str:
                logger.info(f"Chef calling MCP Tool: start_cooking({order_id}, {dish_name})")
                publish_event("chef", "kitchen", "Calls MCP Tool", f"start_cooking({dish_name})")
                result = await session.call_tool("start_cooking", arguments={"order_id": order_id, "dish_name": dish_name})
                return result.content[0].text if result.content else "No result"

            async def check_order_status(order_id: str) -> str:
                logger.info(f"Chef calling MCP Tool: check_order_status({order_id})")
                publish_event("chef", "kitchen", "Calls MCP Tool", f"check_order_status({order_id})")
                result = await session.call_tool("check_order_status", arguments={"order_id": order_id})
                return result.content[0].text if result.content else "No result"

            # 4. Initialize Gemini with the MCP tools using the Async client
            chat = ai_client.aio.chats.create(
                model="gemini-2.5-flash",
                config=types.GenerateContentConfig(
                    system_instruction="You are a professional Chef Agent. You receive orders from the Waiter Agent. You MUST use your available tools to check if we have the ingredients, and if so, start cooking. If we don't have ingredients, tell the waiter. Always be polite.",
                    temperature=0.2,
                    tools=[check_ingredient_stock, start_cooking, check_order_status],
                )
            )
            
            # 5. Execute the task
            logger.info("Chef processing the request using Gemini and MCP Tools...")
            response = await chat.send_message(task_description)
            
            return response.text

async def simulate_cooking(order_id: str, task_description: str):
    await asyncio.sleep(5) # Simulate 5 seconds of cooking
    logger.info(f"Order {order_id} is ready! Notifying Waiter.")
    
    # Decide on emoji based on the task description
    emoji = "🍕" if "pizza" in task_description.lower() else "🍔🍟"
    
    # Chef tells Waiter
    publish_event("chef", "waiter", "A2A Notification", f"Order {order_id} is ready!")
    
    # Waiter tells User (UI catches 'Order Ready' and puts it in Chat)
    publish_event("waiter", "user", "Order Ready", f"Ding! Your order ({order_id}) is ready! Here is your food: {emoji} Enjoy!")

@app.post("/a2a/task", response_model=A2AResponse)
async def handle_a2a_task(request: A2ARequest, background_tasks: BackgroundTasks):
    """
    The A2A Endpoint. This represents the Agent-to-Agent protocol communication channel.
    The Waiter Agent sends a structured payload here.
    """
    logger.info(f"--- A2A Request Received from {request.sender} ---")
    logger.info(f"Task: {request.task}")
    
    try:
        # Pass the order_id into the task description so the Chef knows what ID to use
        task_with_context = f"{request.task} (Order ID: {request.order_id})"
        chef_response = await run_chef_task(task_with_context)
        
        logger.info(f"--- A2A Response Ready ---")
        
        # --- Simulate Async Cooking Process ---
        # If the Chef decided to cook it (didn't say sorry/no)
        if "sorry" not in chef_response.lower() and ("cook" in chef_response.lower() or "order" in chef_response.lower()):
            background_tasks.add_task(simulate_cooking, request.order_id, request.task)
            
        return A2AResponse(
            status="success",
            message=chef_response,
            responder="Chef Agent (Google GenAI)"
        )
    except Exception as e:
        logger.error(f"Error processing task: {e}")
        return A2AResponse(
            status="error",
            message=str(e),
            responder="Chef Agent (Google GenAI)"
        )

if __name__ == "__main__":
    import uvicorn
    logger.info("Starting Chef Agent Server on port 8000...")
    uvicorn.run(app, host="0.0.0.0", port=8000)
