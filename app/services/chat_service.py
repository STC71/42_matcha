"""Business rules for matched-user chat."""
from app.extensions import socketio
from app.repositories import chat_repository as chat_repo
from app.services.notification_service import notify_user


class ChatError(Exception):
    """A chat operation is invalid or unavailable."""

    def __init__(self, message: str):
        self.message = message
        super().__init__(message)


def get_inbox(user_id: int):
    return chat_repo.get_conversations(user_id)


def get_unread_total(user_id: int):
    return chat_repo.get_unread_total(user_id)


def get_conversation(user_id: int, conversation_id: int):
    conversation = chat_repo.get_conversation(user_id, conversation_id)
    if not conversation:
        raise ChatError("This conversation is not available.")

    messages = chat_repo.get_messages(conversation_id)
    chat_repo.mark_messages_read(user_id, conversation_id)
    return conversation, messages


def mark_read(user_id: int, conversation_id: int):
    if not chat_repo.get_conversation(user_id, conversation_id):
        raise ChatError("This conversation is not available.")
    return chat_repo.mark_messages_read(user_id, conversation_id)


def send_message(user_id: int, conversation_id: int, raw_content: str):
    if not isinstance(raw_content, str):
        raise ChatError("Message cannot be empty.")
    content = (raw_content or "").strip()
    if not content:
        raise ChatError("Message cannot be empty.")
    if len(content) > 2000:
        raise ChatError("Messages must be 2000 characters or fewer.")

    result = chat_repo.send_message(user_id, conversation_id, content)
    if result.get("status") == "unavailable":
        raise ChatError("This conversation is no longer available.")

    message = dict(result)
    message["created_at"] = message["created_at"].isoformat()
    notify_user(
        result["recipient_id"],
        "message",
        user_id,
        conversation_id,
    )
    socketio.emit(
        "chat_message",
        message,
        to=f"conversation:{conversation_id}",
    )
    return message


def can_join_conversation(user_id: int, conversation_id: int) -> bool:
    return chat_repo.is_conversation_member(user_id, conversation_id)


def get_conversation_peer(user_id: int, conversation_id: int):
    conversation = chat_repo.get_conversation(user_id, conversation_id)
    return conversation["user_id"] if conversation else None
