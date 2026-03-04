from typing import Optional
from dataclasses import dataclass, field
from datetime import datetime, timedelta


@dataclass
class OrderContext:
    """Tracks the current order being built."""
    platform: Optional[str] = None          # "swiggy" or "zomato"
    restaurant_id: Optional[str] = None
    restaurant_name: Optional[str] = None
    items: list = field(default_factory=list)
    pending_confirmation: bool = False
    comparison_data: Optional[dict] = None  # Holds price comparison results


@dataclass
class ConversationState:
    phone_number: str
    messages: list = field(default_factory=list)   # Claude message history
    order_context: OrderContext = field(default_factory=OrderContext)
    last_active: datetime = field(default_factory=datetime.utcnow)

    def add_user_message(self, text: str):
        self.messages.append({"role": "user", "content": text})
        self.last_active = datetime.utcnow()

    def add_assistant_message(self, text: str):
        self.messages.append({"role": "assistant", "content": text})

    def reset_order(self):
        self.order_context = OrderContext()

    def is_stale(self, timeout_minutes: int = 30) -> bool:
        return datetime.utcnow() - self.last_active > timedelta(minutes=timeout_minutes)


class ConversationStore:
    """In-memory store for all active conversations, keyed by phone number."""

    def __init__(self):
        self._sessions: dict[str, ConversationState] = {}

    def get_or_create(self, phone_number: str) -> ConversationState:
        # Clean up stale sessions opportunistically
        self._cleanup_stale()

        if phone_number not in self._sessions:
            self._sessions[phone_number] = ConversationState(phone_number=phone_number)

        return self._sessions[phone_number]

    def clear(self, phone_number: str):
        self._sessions.pop(phone_number, None)

    def _cleanup_stale(self):
        stale = [k for k, v in self._sessions.items() if v.is_stale()]
        for k in stale:
            del self._sessions[k]


# Singleton store used across the app
conversation_store = ConversationStore()
