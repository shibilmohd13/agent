"""
AGENT ORCHESTRATOR — the brain of the travel planner.

This module is the ONLY place where agent logic lives:
  1. Intent extraction (NLU)
  2. Tool planning (decide which tools to call and in what order)
  3. Tool execution (call tools sequentially, handle errors)
  4. Result synthesis (combine all outputs into final JSON plan)

Normal backend code (DB persistence, HTTP routing) lives in api/routes.py.
Tool implementations live in agent/tools.py.
"""
import asyncio
import logging
from typing import Any, Dict, List

from agent import nlu, tools

logger = logging.getLogger(__name__)


# --------------------------------------------------------------------------- #
# Step 2: Tool Planner
# We decide which tools to call based on extracted intent.
# For this rule-based agent every plan is the same; this structure makes it
# easy to swap in an LLM planner later.
# --------------------------------------------------------------------------- #
def _build_tool_plan(intent: nlu.TravelIntent) -> List[str]:
    """
    Return an ordered list of tool names to execute.
    This is where agent planning logic lives.

    In a more advanced system, this function would use an LLM to dynamically
    decide which tools to skip or add based on intent + available data.
    """
    plan = [
        "search_places",        # Find tourist spots
        "get_transport_options",# Find how to get there
        "get_budget_stays",     # Find where to sleep
        "build_itinerary",      # Schedule places across days
        "estimate_cost",        # Calculate total cost
    ]

    # Agent decision example: if no source, skip transport (can't calculate)
    if intent.source == "Unknown":
        logger.info("No source city detected — using default transport estimate.")

    return plan


# --------------------------------------------------------------------------- #
# Step 3: Tool Executor
# --------------------------------------------------------------------------- #
async def _execute_tools(intent: nlu.TravelIntent) -> Dict[str, Any]:
    """
    Execute tools in sequence, collecting outputs.
    Each tool is called with the relevant parameters from the intent.
    """
    context: Dict[str, Any] = {}
    tool_plan = _build_tool_plan(intent)
    logger.info("Agent tool plan: %s", tool_plan)

    for tool_name in tool_plan:
        logger.info("Executing tool: %s", tool_name)
        try:
            if tool_name == "search_places":
                context["places"] = await tools.search_places(intent.destination)

            elif tool_name == "get_transport_options":
                source = intent.source if intent.source != "Unknown" else "Kochi"
                context["transport"] = await tools.get_transport_options(source, intent.destination)
                context["source_used"] = source

            elif tool_name == "get_budget_stays":
                context["stays"] = await tools.get_budget_stays(intent.destination, intent.budget)

            elif tool_name == "build_itinerary":
                context["itinerary"] = tools.build_itinerary(
                    context.get("places", []),
                    intent.days
                )

            elif tool_name == "estimate_cost":
                context["cost"] = tools.estimate_cost(
                    context.get("transport", []),
                    context.get("stays", []),
                    intent.days,
                    intent.budget,
                )

        except Exception as exc:
            logger.error("Tool '%s' failed: %s", tool_name, exc, exc_info=True)
            context[f"{tool_name}_error"] = str(exc)

    return context


# --------------------------------------------------------------------------- #
# Step 4: Result Synthesizer
# --------------------------------------------------------------------------- #
def _synthesize(intent: nlu.TravelIntent, ctx: Dict[str, Any]) -> Dict[str, Any]:
    """
    Combine all tool outputs into the final structured JSON response.
    """
    cost = ctx.get("cost", {})
    transport = ctx.get("transport", [])
    stays = ctx.get("stays", [])
    places = ctx.get("places", [])
    itinerary = ctx.get("itinerary", [])

    # Choose best transport (cheapest)
    best_transport = sorted(transport, key=lambda t: t.get("cost", 9999))[:3]

    # Choose best stay (cheapest affordable)
    best_stay = sorted(stays, key=lambda s: s.get("price_per_night", 9999))[:3]

    return {
        "destination": intent.destination,
        "days": intent.days,
        "budget": intent.budget,
        "preferences": intent.preferences,
        "source": ctx.get("source_used", intent.source),
        "places_found": places[:10],
        "transport": best_transport,
        "stay": best_stay,
        "itinerary": itinerary,
        "cost_breakdown": cost,
        "nlu_confidence": intent.confidence,
        "agent_steps": [
            "✅ Extracted travel intent via NLU",
            f"✅ Found {len(places)} places to visit in {intent.destination}",
            f"✅ Found {len(transport)} transport options from {ctx.get('source_used', 'nearby city')}",
            f"✅ Found {len(stays)} stay options within budget",
            f"✅ Built {intent.days}-day itinerary",
            f"✅ Estimated total cost: ₹{cost.get('total', 'N/A')}",
        ],
    }


# --------------------------------------------------------------------------- #
# Public API
# --------------------------------------------------------------------------- #
async def plan_trip(prompt: str) -> Dict[str, Any]:
    """
    Main agent entry point. Given a free-text travel prompt, returns a complete
    structured travel plan.

    Flow:
      prompt → NLU → tool plan → execute tools → synthesize → return JSON
    """
    logger.info("Agent received prompt: %s", prompt)

    # Step 1: NLU — extract intent from natural language
    intent = nlu.extract_intent(prompt)
    logger.info("Extracted intent: %s", intent)

    if not intent.destination or intent.destination == "Unknown":
        return {
            "error": "Could not detect a destination. Please mention a city, e.g. 'Plan a trip to Munnar'.",
            "destination": None,
            "nlu_confidence": 0.0,
        }

    # Steps 2-3: Plan + Execute tools
    context = await _execute_tools(intent)

    # Step 4: Synthesize final plan
    plan = _synthesize(intent, context)
    logger.info("Agent completed plan for: %s", intent.destination)
    return plan
