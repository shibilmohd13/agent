# 🧠 Backend Architecture & AI Agent Explanation

This document explains how the AI Travel Planner backend is structured and how the "Agentic" workflow is implemented.

---

## 🏗️ High-Level Architecture

The backend follows a **Modular Agent Architecture**. Instead of a single monolithic script, the logic is split into layers:

1.  **Transport Layer (`main.py` + `api/routes.py`)**: Handles FastAPI setup, CORS, and HTTP request/response.
2.  **Orchestration Layer (`agent/orchestrator.py`)**: The "Brain". Coordinates the entire agent lifecycle.
3.  **Intelligence Layer (`agent/nlu.py`)**: Responsible for "Perception". It understands the user's natural language.
4.  **Action Layer (`agent/tools.py`)**: A toolbox of independent capabilities (searching APIs, calculating costs).
5.  **Data Layer (`db/`)**: Persists plans to a SQLite database using SQLAlchemy.

---

## 🤖 How the AI Agent Works

The agent doesn't just "match keywords"; it follows a **Perceive-Plan-Act** cycle, which is the hallmark of an AI Agent.

### 1. Perception (NLU - `nlu.py`)
When you type *"Plan a 3-day trip to Goa under ₹5000"*, the agent first needs to structure this "raw data".
- **Logic**: Uses optimized regular expressions and keyword banks.
- **Output**: A structured `TravelIntent` object:
  ```json
  {
    "destination": "Goa",
    "days": 3,
    "budget": 5000.0,
    "preferences": ["beach"],
    "confidence": 0.8
  }
  ```

### 2. Planning (`orchestrator.py` -> `_build_tool_plan`)
The Orchestrator looks at the intent and decides what tools are needed to fulfill the request.
- **Logic**: Currently rule-based logic that selects a sequence of tools.
- **Example**: If no "source" city is provided, it might skip transport calculation or use a default.
- **Future-Proof**: This design is "LLM-ready"—you could easily swap the rule-based planner for an OpenAI/Gemini call.

### 3. Action (Tools - `tools.py`)
The agent executes the "Plan" by calling specialized tools.
- **Tool 1: Geocoding**: Converts "Goa" to coordinates using **Nominatim**.
- **Tool 2: Place Discovery**: Searches for attractions via **OpenTripMap** or **Overpass API**.
- **Tool 3: Transport Discovery**: Calculates distance and finds realistic train/bus/flight options.
- **Tool 4: Stay Finder**: Finds budget-friendly hotels and hostels.
- **Tool 5: Cost Estimation**: Intelligently itemizes the budget based on the found data.

### 4. Synthesis (`orchestrator.py` -> `_synthesize`)
The agent gathers all tool outputs and "compiles" them into a human-readable, structured itinerary. It sorts results (e.g., finding the cheapest stay) and formats the final plan for the frontend.

---

## 🛠️ Key Design Patterns

### 🔄 Fallback Strategy
The agent is designed to be **resilient**. Most tools have multiple "Fallbacks":
- **Place Search**: Try OpenTripMap API → Try Overpass API → Use Curated Static Data.
- **Geocoding**: Try Local Cache → Try Nominatim API → Use India Central Coords.

### 🍱 Tool Decoupling
Each tool in `tools.py` can be called independently. You can see this in `routes.py`, where specialized `GET` endpoints exist for `/places`, `/transport`, etc. The agent is simply a "user" of these same tools.

### 📊 Stateless but Persistent
The agent itself is stateless (it processes one request at a time), but the **Orchestrator** ensures that every successful plan is automatically saved to the SQLite DB, allowing the UI to show "Previously Planned Trips".

---

## 🚀 Why this is "Agentic"
- **Autonomy**: It decides which fallback to use without user intervention.
- **Goal-Oriented**: It doesn't just return coordinates; it aims to build a complete *Plan*.
- **Tool Use**: It interacts with external environments (APIs) to gather information it wasn't born with.
