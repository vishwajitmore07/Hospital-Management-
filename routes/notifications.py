from flask import Blueprint, request, jsonify
from database import execute_query
from routes.auth import login_required

notifications_bp = Blueprint('notifications', __name__)

@notifications_bp.route('/', methods=['GET'])
@login_required(roles=['Admin', 'Doctor', 'Nurse'])
def list_notifications():
    notifications = execute_query("SELECT * FROM notifications ORDER BY id DESC LIMIT 50", fetch_all=True)
    return jsonify({"notifications": notifications or []}), 200


@notifications_bp.route('/', methods=['POST'])
@notifications_bp.route('/create', methods=['POST'])
@login_required(roles=['Admin', 'Doctor', 'Nurse'])
def create_notification():
    data = request.get_json() if request.is_json else request.form.to_dict()

    title = data.get('title', '').strip()
    message = data.get('message', '').strip()
    ntype = data.get('type', 'system')

    if not title:
        return jsonify({"error": "Notification title is required"}), 400

    query = """
        INSERT INTO notifications (title, message, type, patient_name, doctor_name, follow_up_date)
        VALUES (%s, %s, %s, %s, %s, %s)
    """
    params = (
        title, message, ntype,
        data.get('patient_name'), data.get('doctor_name'), data.get('follow_up_date')
    )
    nid = execute_query(query, params, commit=True)
    return jsonify({"message": "Notification posted", "notification_id": nid}), 201


@notifications_bp.route('/<int:nid>/read', methods=['POST', 'PUT'])
@login_required(roles=['Admin', 'Doctor', 'Nurse'])
def mark_read(nid):
    execute_query("UPDATE notifications SET is_read = 1 WHERE id = %s", (nid,), commit=True)
    return jsonify({"message": "Marked as read"}), 200
