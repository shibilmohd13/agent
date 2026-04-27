# 🌍 AI Travel Planner

A rule-based AI agent that understands natural language travel requests, dynamically selects tools, and returns a structured trip plan. Built with **FastAPI** (Backend) and **React + Vite** (Frontend).

## 🚀 Getting Started

### 1. Backend Setup (FastAPI)

The backend handles the NLU, tool execution (places, transport, stays), and persistence (SQLite).

1.  **Navigate to the backend directory:**
    ```bash
    cd backend
    ```

2.  **Create and activate a virtual environment:**
    ```bash
    python -m venv venv
    source venv/bin/activate  # On Windows: venv\Scripts\activate
    ```

3.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

4.  **Configuration (Optional):**
    Copy `.env.example` to `.env` and add your `OPENTRIPMAP_API_KEY` for real-world place data.
    ```bash
    cp .env.example .env
    ```

5.  **Run the server:**
    ```bash
    uvicorn main:app --reload
    ```
    The backend will be available at `http://localhost:8000`. You can access the API documentation at `http://localhost:8000/docs`.

---

### 2. Frontend Setup (React + Vite)

The frontend provides a modern UI to interact with the travel planning agent.

1.  **Navigate to the frontend directory:**
    ```bash
    cd frontend
    ```

2.  **Install dependencies:**
    ```bash
    npm install
    ```

3.  **Run the development server:**
    ```bash
    npm run dev
    ```
    The frontend will be available at `http://localhost:5173`.

---

## 🛠️ Project Structure

-   `backend/`: FastAPI application, agent logic, and database models.
    -   `agent/`: Core orchestrator and tool implementations.
    -   `api/`: FastAPI routes.
    -   `db/`: Database configuration and models.
-   `frontend/`: React application built with Vite.
    -   `src/components/`: Reusable UI components.
    -   `src/App.jsx`: Main application logic and state.

## 📝 Features

-   **NLU Understanding**: Extracts destination, duration, and budget from natural language prompts.
-   **Tool-Using Agent**: Dynamically searches for places, transport, and stays.
-   **Structured Itinerary**: Generates a day-focused plan.
-   **Cost Breakdown**: Calculates an estimated budget for the trip.
-   **Persistence**: Saves planned trips to a local SQLite database.
