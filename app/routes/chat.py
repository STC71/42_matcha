from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from app.utils.decorators import login_required
from app.services.chat_service import (
    ChatError,
    can_join_conversation,
    get_conversation,
    get_inbox,
    mark_read,
    send_message,
)

chat_bp = Blueprint("chat", __name__, url_prefix="/chat")

@chat_bp.route("/")
@login_required
def inbox():
    return render_template(
        "chat/inbox.html",
        conversations=get_inbox(session["user_id"]),
    )

@chat_bp.route("/<int:conversation_id>")
@login_required
def conversation(conversation_id):
    try:
        details, messages = get_conversation(session["user_id"], conversation_id)
    except ChatError:
        abort(404)
    return render_template(
        "chat/conversation.html",
        conversation=details,
        messages=messages,
        rtc_ice_servers=current_app.config["RTC_ICE_SERVERS"],
    )


@chat_bp.route("/<int:conversation_id>/messages", methods=["POST"])
@login_required
def post_message(conversation_id):
    if request.is_json:
        payload = request.get_json()
        if not isinstance(payload, dict):
            abort(400)
        content = payload.get("content")
    else:
        content = request.form.get("content")

    try:
        message = send_message(
            session["user_id"],
            conversation_id,
            content,
        )
    except ChatError as error:
        if not request.is_json:
            flash(error.message, "error")
            return redirect(url_for("chat.conversation", conversation_id=conversation_id))
        return jsonify(error=error.message), 400
    if not request.is_json:
        return redirect(url_for("chat.conversation", conversation_id=conversation_id))
    return jsonify(message=message), 201


@chat_bp.route("/<int:conversation_id>/read", methods=["POST"])
@login_required
def read_messages(conversation_id):
    try:
        mark_read(session["user_id"], conversation_id)
    except ChatError as error:
        return jsonify(error=error.message), 404
    return jsonify(status="ok")
