"""Una ronda de llamadas opcionales antes de redactar la respuesta."""
from app.timing import stage

import json
import logging
from collections.abc import Callable
from dataclasses import dataclass

from openai import OpenAI

from app.config import Settings

logger = logging.getLogger("uvicorn.error.tools")
MAX_CALLS = 3


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    parameters: dict
    execute: Callable[[str], dict]


def request_tools(client: OpenAI, settings: Settings, messages: list, tool: Tool) -> list[dict]:
    """Añade al turno temporal la decisión del modelo y un resultado por ID."""
    # Copia temporal: estas instrucciones no deben alcanzar la respuesta final.
    decision_messages = [
        {**messages[0], "content": messages[0]["content"] + "\n"
         "En esta llamada solo decides si debes invocar herramientas. "
         "Si corresponde, solicita las llamadas con sus argumentos. "
         "No redactes la respuesta al usuario ni resumas la evidencia. "
         "Si no necesitas herramientas o faltan datos para invocarlas, "
         "devuelve únicamente SIN_HERRAMIENTA; la respuesta se redactará después."},
        *messages[1:],
    ]
    with stage("tool_decision"):
        decision = client.chat.completions.create(
            model=settings.llm_model,
            messages=decision_messages,
            temperature=settings.temperature,
            top_p=settings.top_p,
            max_tokens=settings.max_tokens,
            tools=[{"type": "function", "function": {
                "name": tool.name, "description": tool.description, "parameters": tool.parameters,
            }}],
            tool_choice="auto",
        ).choices[0].message
    calls = decision.tool_calls or []
    if not calls:
        return []
    if len(calls) > MAX_CALLS:
        logger.warning("tool=%s requested=%d limit=%d", tool.name, len(calls), MAX_CALLS)
        error = {"error": f"Solicita como máximo {MAX_CALLS} consultas por turno."}
        messages[0] = {**messages[0], "content": messages[0]["content"] + "\n"
                       + "No se ejecutaron herramientas por exceso de llamadas. " + error["error"]}
        return [error]

    # Conservar también los metadatos de Gemini (firma de razonamiento).
    messages.append(decision.model_dump(exclude_none=True))
    results = []
    for i, call in enumerate(calls, 1):
        logger.info("tool=%s attempt=%d id=%s", tool.name, i, call.id)
        if call.type == "function" and call.function.name == tool.name:
            with stage("tool_execution"):
                result = tool.execute(call.function.arguments)
        else:
            result = {"error": "Herramienta desconocida."}
        logger.info("tool=%s id=%s result=%s", tool.name, call.id, result)
        results.append(result)
        messages.append({"role": "tool", "tool_call_id": call.id,
                         "content": json.dumps(result, ensure_ascii=False)})
    return results
