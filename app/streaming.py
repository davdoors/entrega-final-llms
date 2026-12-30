"""Puente entre el SDK síncrono y la respuesta HTTP asíncrona."""
import asyncio
import json
from threading import Event

from fastapi import HTTPException


class Disconnected(Exception):
    pass


async def events(run):
    loop = asyncio.get_running_loop()
    queue = asyncio.Queue()
    stopped = Event()

    def emit(kind, data):
        if stopped.is_set():
            raise Disconnected
        loop.call_soon_threadsafe(queue.put_nowait, (kind, data))

    def produce():
        # El RLock y el cliente de Gemini se usan siempre en el mismo hilo.
        try:
            response = run(emit)
            emit("done", response.model_dump())
        except Disconnected:
            return
        except HTTPException as exc:
            if not stopped.is_set():
                emit("error", exc.detail)
        except Exception:
            if not stopped.is_set():
                emit("error", "Se interrumpió la respuesta. Vuelve a intentarlo.")

    worker = loop.run_in_executor(None, produce)
    try:
        while True:
            kind, data = await queue.get()
            yield json.dumps({"type": kind, "data": data}, ensure_ascii=False) + "\n"
            if kind in ("done", "error"):
                await worker
                return
    finally:
        stopped.set()
        worker.cancel()
