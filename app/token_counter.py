"""Estimación local del tamaño del texto, independiente del proveedor."""
from functools import lru_cache

import tiktoken


class TokenizerUnavailable(RuntimeError):
    """No se pudo cargar el vocabulario local o descargarlo."""


@lru_cache(maxsize=1)
def _encoding() -> tiktoken.Encoding:
    try:
        return tiktoken.get_encoding("o200k_base")
    except (OSError, ValueError) as exc:
        raise TokenizerUnavailable from exc


def count_tokens(text: str) -> int:
    # Las secuencias especiales escritas por el usuario son texto normal.
    return len(_encoding().encode_ordinary(text))
