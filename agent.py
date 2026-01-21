from __future__ import annotations

import ast
import json
import math
from datetime import datetime
from pathlib import Path
from typing import Any

import inspect
import requests
import openai

# Patch for older langchain-community versions missing RAW_SCHEMA_QUERY.
try:
    import langchain_community.graphs.memgraph_graph as _memgraph_graph

    if not hasattr(_memgraph_graph, "RAW_SCHEMA_QUERY"):
        _memgraph_graph.RAW_SCHEMA_QUERY = "CALL llm_util.schema('raw') YIELD schema RETURN schema"
except Exception:  # noqa: BLE001
    pass

# Patch for older langchain-community versions missing _signature in Baichuan chat model.
try:
    import langchain_community.chat_models.baichuan as _baichuan

    if not hasattr(_baichuan, "_signature"):
        def _signature(obj):  # type: ignore[override]
            return inspect.signature(obj)

        _baichuan._signature = _signature
except Exception:  # noqa: BLE001
    pass

from langchain.agents import AgentType, initialize_agent
from langchain_openai import ChatOpenAI
from langchain.memory import ConversationBufferMemory
from langchain.tools import tool

from config import MEMORY_PATH, OPENAI_API_KEY
from logger import setup_logging
from tools.crypto import crypto_price
from tools.file_io import read_file, write_file
from tools.fx import fx_rate
from tools.geocoding import geocode_city
from tools.terminal import terminal_exec
from tools.weather import weather_by_coordinates
from tools.web_search import web_search

logger = setup_logging()


def _ensure_memory_file() -> None:
    MEMORY_PATH.parent.mkdir(parents=True, exist_ok=True)
    if not MEMORY_PATH.exists():
        MEMORY_PATH.write_text("[]", encoding="utf-8")


def _append_summary(summary: str) -> None:
    _ensure_memory_file()
    try:
        data = json.loads(MEMORY_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        data = []

    record = {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "summary": summary,
    }
    data.append(record)
    MEMORY_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info("Memory updated")


def _summarize_dialogue(user_text: str, assistant_text: str, llm: ChatOpenAI) -> str:
    prompt = (
        "Summarize this exchange in one short sentence:\n"
        f"User: {user_text}\n"
        f"Assistant: {assistant_text}\n"
        "Summary:"
    )
    return llm.predict(prompt).strip()


SAFE_NAMES = {
    "pi": math.pi,
    "e": math.e,
    "tau": math.tau,
    "sqrt": math.sqrt,
    "log": math.log,
    "log10": math.log10,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "asin": math.asin,
    "acos": math.acos,
    "atan": math.atan,
    "degrees": math.degrees,
    "radians": math.radians,
}


class SafeEval(ast.NodeVisitor):
    allowed_nodes = (
        ast.Expression,
        ast.BinOp,
        ast.UnaryOp,
        ast.Num,
        ast.Constant,
        ast.Add,
        ast.Sub,
        ast.Mult,
        ast.Div,
        ast.FloorDiv,
        ast.Mod,
        ast.Pow,
        ast.UAdd,
        ast.USub,
        ast.Load,
        ast.Name,
        ast.Call,
    )

    def visit(self, node: ast.AST) -> Any:
        if not isinstance(node, self.allowed_nodes):
            raise ValueError(f"Unsupported expression: {type(node).__name__}")
        return super().visit(node)

    def visit_Name(self, node: ast.Name) -> Any:
        if node.id not in SAFE_NAMES:
            raise ValueError(f"Unknown name: {node.id}")
        return SAFE_NAMES[node.id]

    def visit_Call(self, node: ast.Call) -> Any:
        if not isinstance(node.func, ast.Name) or node.func.id not in SAFE_NAMES:
            raise ValueError("Only math functions are allowed.")
        for arg in node.args:
            self.visit(arg)
        return None


@tool("python_calc")
def python_calc(expression: str) -> str:
    """Evaluate a math expression safely."""
    logger.info("Tool selected: python_calc | expression=%s", expression)
    try:
        tree = ast.parse(expression, mode="eval")
        SafeEval().visit(tree)
        result = eval(compile(tree, "<expression>", "eval"), {"__builtins__": {}}, SAFE_NAMES)
        return str(result)
    except Exception as exc:  # noqa: BLE001
        return f"Calculation error: {exc}"


@tool("http_get")
def http_get(request_json: str) -> str:
    """HTTP GET request. Input JSON keys: url, params."""
    logger.info("Tool selected: http_get")
    try:
        payload = json.loads(request_json)
        url = payload.get("url")
        params = payload.get("params", {})
        if not url:
            return "Missing url."
        response = requests.get(url, params=params, timeout=15)
        response.raise_for_status()
        return response.text[:4000]
    except Exception as exc:  # noqa: BLE001
        logger.exception("HTTP GET error")
        return f"HTTP GET error: {exc}"


SYSTEM_PROMPT = (
    "You are an AI agent with tools. Follow these rules:\n"
    "- Always respond in Russian.\n"
    "- If user asks for weather by city name, ALWAYS call geocode_city first, "
    "then weather_by_coordinates with 'latitude,longitude'.\n"
    "- Use web_search for external information.\n"
    "- Use crypto_price for crypto rates, fx_rate for fiat rates.\n"
    "- Use python_calc for calculations.\n"
    "- Use terminal_exec for allowed terminal actions.\n"
    "- Use read_file/write_file for file I/O.\n"
    "- If context is insufficient, ask a clarifying question.\n"
    "- Respond clearly with structured bullet points where helpful."
)


class AgentRunner:
    def __init__(self) -> None:
        if not OPENAI_API_KEY:
            raise RuntimeError("OPENAI_API_KEY is not set.")

        self.llm = ChatOpenAI(
            model_name="gpt-4",
            temperature=0.2,
            openai_api_key=OPENAI_API_KEY,
        )
        self.memory = ConversationBufferMemory(
            memory_key="chat_history",
            return_messages=True,
        )
        tools = [
            web_search,
            geocode_city,
            weather_by_coordinates,
            crypto_price,
            fx_rate,
            read_file,
            write_file,
            terminal_exec,
            python_calc,
            http_get,
        ]
        self.agent = initialize_agent(
            tools=tools,
            llm=self.llm,
            agent=AgentType.CHAT_CONVERSATIONAL_REACT_DESCRIPTION,
            verbose=False,
            memory=self.memory,
            agent_kwargs={"system_message": SYSTEM_PROMPT},
        )

    def run(self, user_text: str) -> str:
        try:
            response = self.agent.run(user_text)
        except openai.PermissionDeniedError:
            logger.exception("OpenAI permission error")
            return "OpenAI недоступен в текущем регионе. Используйте доступный регион или другой ключ."

        summary = _summarize_dialogue(user_text, response, self.llm)
        _append_summary(summary)
        return response


_AGENT: AgentRunner | None = None


def get_agent() -> AgentRunner:
    global _AGENT
    if _AGENT is None:
        _AGENT = AgentRunner()
    return _AGENT

