from threading import Lock

from flask import request, session
from flask_socketio import emit, join_room

from app.extensions import socketio
from app.repositories import user_repository as user_repo
from app.services.chat_service import can_join_conversation, get_conversation_peer

_connections_by_user: dict[int, set[str]] = {}
_connections_lock = Lock()
MAX_SDP_LENGTH = 12000
MAX_CANDIDATE_LENGTH = 2048


def _validated_webrtc_payload(kind, payload):
    if not isinstance(payload, dict):
        return None

    if kind in ("offer", "answer"):
        sdp = payload.get("sdp")
        media = payload.get("media")
        if (
            payload.get("type") != kind
            or not isinstance(sdp, str)
            or len(sdp) > MAX_SDP_LENGTH
            or media not in ("audio", "video")
        ):
            return None
        return {"type": kind, "sdp": sdp, "media": media}

    if kind == "ice":
        candidate = payload.get("candidate")
        sdp_mid = payload.get("sdpMid")
        line_index = payload.get("sdpMLineIndex")
        username_fragment = payload.get("usernameFragment")
        if (
            not isinstance(candidate, str)
            or len(candidate) > MAX_CANDIDATE_LENGTH
            or (sdp_mid is not None and (
                not isinstance(sdp_mid, str) or len(sdp_mid) > 128
            ))
            or (line_index is not None and (
                type(line_index) is not int or not 0 <= line_index <= 65535
            ))
            or (username_fragment is not None and (
                not isinstance(username_fragment, str)
                or len(username_fragment) > 256
            ))
        ):
            return None
        return {
            "candidate": candidate,
            "sdpMid": sdp_mid,
            "sdpMLineIndex": line_index,
            "usernameFragment": username_fragment,
        }

    if kind == "hangup" and not payload:
        return {}
    return None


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


@socketio.on("webrtc_signal")
def handle_webrtc_signal(data):
    user_id = session.get("user_id")
    conversation_id = data.get("conversation_id") if isinstance(data, dict) else None
    kind = data.get("kind") if isinstance(data, dict) else None
    payload = data.get("payload") if isinstance(data, dict) else None
    validated_payload = _validated_webrtc_payload(kind, payload)

    if (
        type(user_id) is not int
        or type(conversation_id) is not int
        or validated_payload is None
    ):
        emit("webrtc_error", {"message": "Invalid call signal."})
        return

    peer_id = get_conversation_peer(user_id, conversation_id)
    if peer_id is None:
        emit("webrtc_error", {"message": "This conversation is not available."})
        return

    socketio.emit(
        "webrtc_signal",
        {
            "conversation_id": conversation_id,
            "from_user_id": user_id,
            "kind": kind,
            "payload": validated_payload,
        },
        to=f"user:{peer_id}",
    )
