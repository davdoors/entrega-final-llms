from uuid import UUID, uuid4

from app.schemas import ConversationMessage


class ConversationStore:
    """
    Almacena y gestiona las conversaciones.
    """
    def __init__(self) -> None:
        self._conversations: dict[UUID, list[ConversationMessage]] = {}

    def create(self) -> UUID:
        """
        Crea una nueva conversación.
        """
        conversation_id = uuid4()
        self._conversations[conversation_id] = []
        return conversation_id

    def get_history(
        self,
        conversation_id: UUID,
    ) -> list[ConversationMessage]:
        return self._conversations[conversation_id].copy()

    def append(
        self,
        conversation_id: UUID,
        message: ConversationMessage,
    ) -> None:
        self._conversations[conversation_id].append(message)


conversation_store = ConversationStore()