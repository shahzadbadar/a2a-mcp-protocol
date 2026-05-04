from mcp.server.fastmcp import FastMCP
import logging

# Set up logging for the MCP Server
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("mcp_server")

# Initialize FastMCP Server
mcp = FastMCP("Kitchen Backend")

# In-memory "database"
INVENTORY = {
    "burger": 10,
    "fries": 50,
    "salad": 0,    # Out of stock to test failure
    "pizza": 0,    # Out of stock
    "chicken": 0   # Out of stock
}

ORDER_STATUS = {}

@mcp.tool()
def check_ingredient_stock(ingredient: str) -> str:
    """Check how much of an ingredient is currently in the kitchen inventory.
    Returns a string indicating the current stock level."""
    logger.info(f"Checking stock for {ingredient}")
    
    ingredient_lower = ingredient.lower()
    
    if "pizza" in ingredient_lower or "dough" in ingredient_lower or "cheese" in ingredient_lower:
        return "We have all the ingredients for a pizza in stock!"
        
    if "burger" in ingredient_lower or "bun" in ingredient_lower or "lettuce" in ingredient_lower:
        return "We are missing lettuce and buns! We cannot make a burger."
        
    return f"We don't carry {ingredient} in our kitchen inventory."

@mcp.tool()
def start_cooking(order_id: str, dish_name: str) -> str:
    """Start cooking a dish and update the kitchen order status.
    Returns a confirmation string."""
    logger.info(f"Starting to cook {dish_name} (Order ID: {order_id})")
    
    ORDER_STATUS[order_id] = "Cooking"
    return f"Order {order_id} for '{dish_name}' is now being cooked in the kitchen!"

@mcp.tool()
def check_order_status(order_id: str) -> str:
    """Check the current status of an order in the kitchen.
    Returns the status string."""
    status = ORDER_STATUS.get(order_id, "Unknown (Not Started)")
    return f"Order {order_id} status: {status}"

if __name__ == "__main__":
    # Run the MCP server over standard input/output (stdio)
    # This allows the Chef Agent to spawn this script as a subprocess and communicate with it securely.
    logger.info("Starting Kitchen MCP Server over stdio...")
    mcp.run()
