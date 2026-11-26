from flask import Blueprint, request, jsonify
from database import execute_query
from routes.auth import login_required

settings_bp = Blueprint('settings', __name__)

@settings_bp.route('/', methods=['GET'])
@login_required(roles=['Admin', 'Doctor', 'Nurse'])
def get_settings():
    rows = execute_query("SELECT setting_key, setting_value FROM global_settings", fetch_all=True)
    settings = {r['setting_key']: r['setting_value'] for r in rows} if rows else {
        "hospital_name": "HealthVision Medical Center",
        "hospital_email": "contact@healthvision.com",
        "hospital_phone": "+1 (800) 555-HEALTH",
        "emergency_contact": "+1 (800) 911-HVMC",
        "consultation_fee": "50",
        "operating_hours": "08:00 AM - 08:00 PM"
    }
    return jsonify({"settings": settings}), 200


@settings_bp.route('/', methods=['POST'])
@settings_bp.route('/update', methods=['POST'])
@login_required(roles=['Admin'])
def save_settings():
    data = request.get_json() if request.is_json else request.form.to_dict()

    for key, val in data.items():
        query = """
            INSERT INTO global_settings (setting_key, setting_value)
            VALUES (%s, %s)
            ON DUPLICATE KEY UPDATE setting_value = VALUES(setting_value)
        """
        execute_query(query, (key, str(val)), commit=True)

    return jsonify({"message": "Settings updated successfully"}), 200


@settings_bp.route('/reset-token', methods=['POST'])
@login_required(roles=['Admin'])
def reset_token_counter():
    query = """
        INSERT INTO sequence_counters (counter_key, current_value)
        VALUES ('appointment_token', 0)
        ON DUPLICATE KEY UPDATE current_value = 0, updated_at = NOW()
    """
    execute_query(query, commit=True)
    return jsonify({"message": "Patient visit token counter explicitly reset to 0."}), 200
