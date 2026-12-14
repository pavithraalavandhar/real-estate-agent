from typing import Dict, Any, List
from langchain_openai import ChatOpenAI
from langchain.agents import create_tool_calling_agent, AgentExecutor
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import HumanMessage, AIMessage

from app.config import settings
from app.agent.prompts import SYSTEM_PROMPT
from app.agent.memory import session_memory
from app.tools.nominatim_tool import geocode_location
from app.tools.opentripmap_tool import find_nearby_places
from app.tools.listings_tool import search_listings
from app.tools.india_rental_tool import search_rental_listings
from app.tools.commute_tool import estimate_commute
from app.tools.session_tool import make_update_preferences_tool
from app.observability.langfuse_client import get_langfuse_handler

BASE_TOOLS = [
    geocode_location,
    find_nearby_places,
    search_listings,
    search_rental_listings,
    estimate_commute,
]

_gemini_llm = None
_groq_llm = None


def get_gemini_llm() -> ChatOpenAI:
    """Gemini, called through its OpenAI-compatible endpoint so the rest of the
    LangChain stack (tool calling, streaming, etc.) works unmodified."""
    global _gemini_llm

    if _gemini_llm is None:
        _gemini_llm = ChatOpenAI(
            model=settings.gemini_model_name,
            api_key=settings.gemini_api_key,
            base_url=settings.gemini_base_url,
            temperature=0.3,
        )

    return _gemini_llm


def get_groq_llm() -> ChatOpenAI:
    """Groq, called through its OpenAI-compatible endpoint so the rest of the
    LangChain stack (tool calling, streaming, etc.) works unmodified."""
    global _groq_llm

    if _groq_llm is None:
        _groq_llm = ChatOpenAI(
            model=settings.groq_model_name,
            api_key=settings.groq_api_key,
            base_url=settings.groq_base_url,
            temperature=0.3,
        )

    return _groq_llm


def build_agent_executor(session_id: str, llm: ChatOpenAI) -> AgentExecutor:
    """Build a fresh agent executor per request, since the update_session_preferences
    tool is scoped (closed over) a specific session_id."""
    tools = BASE_TOOLS + [make_update_preferences_tool(session_id)]

    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", SYSTEM_PROMPT),
            MessagesPlaceholder("chat_history", optional=True),
            ("human", "{input}"),
            MessagesPlaceholder("agent_scratchpad"),
        ]
    )
    agent = create_tool_calling_agent(llm, tools, prompt)
    return AgentExecutor(
        agent=agent,
        tools=tools,
        verbose=True,
        max_iterations=8,
        handle_parsing_errors=True,
        return_intermediate_steps=True,
    )


def _history_to_messages(history: List[Dict[str, str]]):
    msgs = []
    for turn in history:
        if turn["role"] == "user":
            msgs.append(HumanMessage(content=turn["content"]))
        else:
            msgs.append(AIMessage(content=turn["content"]))
    return msgs


def is_retryable_llm_error(error: Exception) -> bool:
    text = str(error).lower()

    retryable_errors = [
        "429",
        "quota",
        "resource exhausted",
        "rate limit",
        "token",
        "too many requests",
        "service unavailable",
        "temporarily unavailable",
        "500",
        "503",
        "timeout",
        "deadline exceeded",
        # Config/auth problems should also fall back to Groq rather than
        # bubbling up as a raw 500 — e.g. a missing/blank GEMINI_API_KEY
        # raises openai.OpenAIError at client-construction time, and its
        # message doesn't contain any of the keywords above.
        "api_key",
        "api key",
        "authentication",
        "unauthorized",
        "invalid_api_key",
        "401",
        "403",
        "permission",
    ]

    return any(keyword in text for keyword in retryable_errors)


def run_agent_turn(session_id: str, message: str) -> Dict[str, Any]:
    state = session_memory.get(session_id)
    chat_history = _history_to_messages(state.get("conversation_history", []))

    session_context = (
        "\n\n[Current session memory — use this, don't ask for info the user already gave]\n"
        f"Budget: {state.get('budget')}\n"
        f"Preferred localities: {state.get('preferred_localities')}\n"
        f"Commute preference: {state.get('commute')}\n"
        f"Family size: {state.get('family_size')}\n"
        f"Must-have amenities: {state.get('must_have_amenities')}\n"
        f"Liked homes: {state.get('liked_homes')}\n"
        f"Rejected homes: {state.get('rejected_homes')}\n"
    )

    handler = get_langfuse_handler(session_id)
    callbacks = [handler] if handler else []

    try:
        # Primary LLM - Gemini. Building the LLM client (get_gemini_llm())
        # can itself raise (e.g. missing/blank API key) before the executor
        # ever runs an inference call, so it must stay inside this try block.
        executor = build_agent_executor(
            session_id,
            get_gemini_llm(),
        )

        result = executor.invoke(
            {
                "input": message + session_context,
                "chat_history": chat_history,
            },
            config={
                "callbacks": callbacks,
                "metadata": {
                    "session_id": session_id,
                    "provider": "gemini",
                },
            },
        )

    except Exception as gemini_error:

        if is_retryable_llm_error(gemini_error):

            print("Gemini failed. Falling back to Groq...")
            print(gemini_error)

            try:
                executor = build_agent_executor(
                    session_id,
                    get_groq_llm(),
                )

                result = executor.invoke(
                    {
                        "input": message + session_context,
                        "chat_history": chat_history,
                    },
                    config={
                        "callbacks": callbacks,
                        "metadata": {
                            "session_id": session_id,
                            "provider": "groq",
                        },
                    },
                )

            except Exception as groq_error:
                print("Groq also failed.")
                print(groq_error)

                reply = (
                    "I ran into a hitch while looking that up — both Gemini and Groq "
                    "are currently unavailable. Please try again in a few moments."
                )

                session_memory.append_history(session_id, "user", message)
                session_memory.append_history(session_id, "assistant", reply)

                return {
                    "reply": reply,
                    "properties": [],
                    "rental_listings": [],
                    "map_data": None,
                    "session_state": session_memory.get(session_id),
                }

        else:
            raise

    reply = result.get("output", "")

    # Pull structured data out of tool calls so the frontend can render
    # property cards and a map instead of parsing free text.
    properties = []
    rental_listings = []
    amenities = []
    map_center = None

    for action, observation in result.get("intermediate_steps", []):
        tool_name = getattr(action, "tool", "")

        if tool_name == "search_listings" and isinstance(observation, dict):
            properties = observation.get("listings", [])

        elif tool_name == "search_rental_listings" and isinstance(observation, dict):
            rental_listings.extend(observation.get("listings", []))

        elif tool_name == "find_nearby_places" and isinstance(observation, dict):
            amenities.extend(observation.get("places", []))

        elif tool_name == "geocode_location" and isinstance(observation, dict):
            if "lat" in observation and "lon" in observation and map_center is None:
                map_center = {
                    "lat": observation["lat"],
                    "lon": observation["lon"],
                    "label": observation.get("display_name", ""),
                }

    map_data = None
    if map_center or rental_listings or amenities:
        map_data = {
            "center": map_center,
            "rental_listings": rental_listings,
            "amenities": amenities,
        }

    session_memory.append_history(session_id, "user", message)
    session_memory.append_history(session_id, "assistant", reply)

    return {
        "reply": reply,
        "properties": properties,
        "rental_listings": rental_listings,
        "map_data": map_data,
        "session_state": session_memory.get(session_id),
    }