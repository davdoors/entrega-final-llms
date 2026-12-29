"""Historial en memoria, con operaciones serializadas por conversación."""
from collections.abc import Callable
from dataclasses import dataclass, field
from threading import RLock
from uuid import UUID, uuid4

from app.schemas import ConversationMessage
from app.token_counter import count_tokens

HISTORY_RESERVE_PERCENT = 30


@dataclass
class Conversation:
    history: list[ConversationMessage] = field(default_factory=list)
    lock: RLock = field(default_factory=RLock)

    def context(
        self, max_tokens: int, *, counter: Callable[[str], int] = count_tokens,
    ) -> list[ConversationMessage]:
        """Conserva hasta tres turnos y reserva margen por la diferencia con Gemini."""
        remaining = max_tokens * (100 - HISTORY_RESERVE_PERCENT) // 100
        with self.lock:
            start = len(self.history)
            for _ in range(min(3, start // 2)):
                turn = self.history[start - 2:start]
                cost = sum(counter(message.content) for message in turn)
                if cost > remaining:
                    break
                remaining -= cost
                start -= 2
            return self.history[start:]

    def add_turn(self, question: str, answer: str) -> None:
        with self.lock:
            self.history.extend([
                ConversationMessage(role="user", content=question),
                ConversationMessage(role="assistant", content=answer),
            ])

    def reset(self) -> None:
        with self.lock:
            self.history.clear()


class ConversationStore:
    def __init__(self) -> None:
        self._conversations: dict[UUID, Conversation] = {}

    def create(self) -> UUID:
        conversation_id = uuid4()
        self._conversations[conversation_id] = Conversation()
        return conversation_id

    def get(self, conversation_id: UUID) -> Conversation:
        return self._conversations[conversation_id]

    def get_history(self, conversation_id: UUID) -> list[ConversationMessage]:
        conversation = self.get(conversation_id)
        with conversation.lock:
            return conversation.history.copy()


conversation_store = ConversationStore()
