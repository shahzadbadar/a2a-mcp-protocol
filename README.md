# A2A & MCP Protocol Demonstrator (Kitchen Edition 🍳)

Welcome! This is an educational app designed to demonstrate two incredibly powerful AI agent concepts in a simple, highly visual way:

1.  **A2A Protocol (Agent-to-Agent):** How different AI agents talk to each other, even if they were built by different companies using different SDKs.
2.  **MCP (Model Context Protocol):** How agents securely access data and tools (like databases or APIs) in the real world.

We use a **Kitchen Analogy** with a beautiful live-animated Web UI to make this easy to understand.

---

## 📖 The Kitchen Analogy

Imagine a restaurant:
*   **The Waiter (LangChain Agent):** Talks to the customer, takes the order, and translates it into a standard "kitchen ticket."
*   **The Chef (Google GenAI Agent):** Takes the ticket, checks the pantry, and cooks the food.
*   **The Pantry/Kitchen (MCP Server):** The database where ingredients are stored and where the cooking actually happens.

### How it maps to the tech:
1.  **SDK Agnostic (The Interoperability):** The Waiter is built using **LangChain**, while the Chef is built using **Google's GenAI SDK**. They speak different internal languages, but they communicate flawlessly using a standard A2A JSON payload over HTTP.
2.  **Model Context Protocol (MCP):** The Chef doesn't magically know what's in the pantry. Instead, the Chef connects to an **MCP Server** (the Kitchen Backend) via standard input/output. MCP acts like a universal adapter, providing the Chef with specific tools (`check_ingredient_stock` and `start_cooking`).

---

## 🛠️ Architecture

Our application runs entirely via **Docker Compose**, orchestrating multiple microservices:
1.  `event-hub`: A tiny central service that broadcasts live events to the UI via Server-Sent Events (SSE).
2.  `chef`: The Google GenAI agent that runs the A2A API endpoint and internally spawns the Kitchen MCP server.
3.  `waiter`: The LangChain agent that serves the Web UI and handles your chat messages.

---

## 🚀 Setup & Installation (One Command)

**Prerequisites:** You must have **Docker** and **Docker Compose** installed, along with a Google Gemini API Key.

1.  **Clone or Open the Folder**
    Open your terminal in the `a2a` directory.
    
2.  **Add your API Key**
    Copy the example environment file and add your key:
    ```bash
    cp .env.example .env
    ```
    Open `.env` and set your `GEMINI_API_KEY`.

3.  **Run with Docker Compose**
    ```bash
    docker-compose up --build
    ```

---

## 🏃‍♂️ Running the Demo

1. Once Docker Compose says the services are running, open your browser to:
   👉 **[http://localhost:8080](http://localhost:8080)**

2. You will see a split-pane interface:
   * **Left Side (Chat):** Talk to the Waiter. Try saying *"I'd like a burger and fries please."* or *"Can I get a salad?"*
   * **Right Side (Live Architecture):** Watch the data flow! When you send a message, you will see a visual representation of the A2A request flying from the Waiter to the Chef, and the Chef using the MCP protocol to talk to the Kitchen.

Happy learning!
