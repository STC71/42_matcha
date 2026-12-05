from threading import Lock

from flask import request, session
from flask_socketio import emit, join_room

from app.extensions import socketio
from app.repositories import user_repository as user_repo
from app.services.chat_service import can_join_conversation

_connections_by_user: dict[int, set[str]] = {}
_connections_lock = Lock()


@socketio.on("connect")
def handle_connect(auth=None):
    user_id = session.get("user_id")
    if not user_id:
        return False

    join_room(f"user:{user_id}")
    with _connections_lock:
        _connections_by_user.setdefault(user_id, set()).add(request.sid)
    user_repo.update_last_seen(user_id)


@socketio.on("disconnect")
def handle_disconnect():
    user_id = session.get("user_id")
    if not user_id:
        return

    with _connections_lock:
        connections = _connections_by_user.get(user_id, set())
        connections.discard(request.sid)
        is_last_connection = not connections
        if is_last_connection:
            _connections_by_user.pop(user_id, None)

    if is_last_connection:
        user_repo.set_offline(user_id)


@socketio.on("join_conversation")
def handle_join_conversation(data):
    user_id = session.get("user_id")
    conversation_id = data.get("conversation_id") if isinstance(data, dict) else None
    if (
        not user_id
        or type(conversation_id) is not int
        or not can_join_conversation(user_id, conversation_id)
    ):
        emit("chat_error", {"message": "This conversation is not available."})
        return
    join_room(f"conversation:{conversation_id}")
