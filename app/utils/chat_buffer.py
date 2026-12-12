import time
from typing import Optional
from collections import deque
from dataclasses import dataclass


@dataclass
class ChatMessageItem():
    message_id: int
    user_id: int
    author_name: str
    status: Optional[int]
    text: str
    reply_to_id: Optional[int]
    timestamp: float
    bot_reaction: Optional[str] = None


class ChatBufferManager():
    def __init__(self, maxlen: int = 25) -> None:
        self.maxlen = maxlen
        self._buffers: dict[int, deque[ChatMessageItem]] = {}

    def _get_or_create_queue(self, chat_id) -> deque[ChatMessageItem]:
        if chat_id not in self._buffers:
            self._buffers[chat_id] = deque(maxlen=self.maxlen)
        return self._buffers[chat_id]

    def add_message(self, chat_id: int, message_id: int, user_id: int, author_name: str, text: str, status: Optional[int] = None, reply_to_id: Optional[int] = None, timestamp: Optional[float] = None) -> None:
        queue = self._get_or_create_queue(chat_id)
        if any(item.message_id == message_id for item in queue):
            return

        item = ChatMessageItem(
            message_id=message_id,
            user_id=user_id,
            author_name=author_name,
            status=status,
            text=text,
            reply_to_id=reply_to_id,
            timestamp=timestamp if timestamp is not None else time.time(),
        )
        queue.append(item)

    def get_context(self, chat_id: int, limit: Optional[int] = None) -> list[ChatMessageItem]:
        queue = self._buffers.get(chat_id)
        if not queue:
            return []
        items = list(queue)
        if limit is not None and limit > 0:
            return items[-limit:]
        return items

    def mark_bot_action(self, chat_id: int, message_id: int, summary: str) -> None:
        queue = self._buffers.get(chat_id)
        if not queue:
            return
        for item in reversed(queue):
            if item.message_id == message_id:
                item.bot_reaction = summary
                break

    def clear_chat(self, chat_id: int) -> None:
        if chat_id in self._buffers:
            self._buffers[chat_id].clear()


chat_buffer = ChatBufferManager(maxlen=25)
