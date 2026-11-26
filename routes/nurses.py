from flask import Blueprint, request, jsonify
from werkzeug.security import generate_password_hash
from database import execute_query
from routes.auth import login_required

nurses_bp = Blueprint('nurses', __name__)

@nurses_bp.route('/', methods=['GET'])
@login_required(roles=['Admin', 'Doctor', 'Nurse'])
def list_nurses():
    query = """
        SELECT n.*, dept.name as department_name, u.email as user_email
        FROM nurses n
        LEFT JOIN departments dept ON n.department_id = dept.id
        JOIN users u ON n.user_id = u.id
        WHERE n.is_deleted = 0
        ORDER BY n.id DESC
    """
    nurses = execute_query(query, fetch_all=True)
    return jsonify({"nurses": nurses or []}), 200


@nurses_bp.route('/', methods=['POST'])
@nurses_bp.route('/create', methods=['POST'])
@login_required(roles=['Admin'])
def create_nurse():
    data = request.get_json() if request.is_json else request.form.to_dict()

    email = data.get('email', '').strip().lower()
    password = data.get('password', '').strip()
    confirm_password = data.get('confirm_password', '').strip()
    full_name = data.get('full_name', '').strip()
    phone = data.get('phone', '').strip()

    if not email or not full_name or not phone:
        return jsonify({"error": "Full Name, Email, and Phone Number are required"}), 400

    if not password or len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters long"}), 400

    if password != confirm_password:
        return jsonify({"error": "Password and Confirm Password do not match"}), 400

    existing_user = execute_query("SELECT id FROM users WHERE LOWER(email) = %s", (email,), fetch_one=True)
    if existing_user:
        return jsonify({"error": "A user with this email address already exists"}), 400

    pw_hash = generate_password_hash(password)

    user_id = execute_query(
        "INSERT INTO users (email, password_hash, role, full_name) VALUES (%s, %s, %s, %s)",
        (email, pw_hash, "Nurse", full_name),
        commit=True
    )

    dept_id = data.get('department_id') or None
    query = """
        INSERT INTO nurses (
            user_id, full_name, email, phone, department_id, shift, availability
        ) VALUES (%s, %s, %s, %s, %s, %s, %s)
    """
    params = (
        user_id, full_name, email, phone, dept_id,
        data.get('shift', 'Morning'), data.get('availability', 'On Duty')
    )
    nurse_id = execute_query(query, params, commit=True)

    return jsonify({"message": "Nurse created successfully", "nurse_id": nurse_id, "user_id": user_id}), 201


@nurses_bp.route('/<int:nurse_id>/update', methods=['POST', 'PUT'])
@login_required(roles=['Admin', 'Nurse'])
def update_nurse(nurse_id):
    nurse = execute_query("SELECT * FROM nurses WHERE id = %s AND is_deleted = 0", (nurse_id,), fetch_one=True)
    if not nurse:
        return jsonify({"error": "Nurse not found"}), 404

    data = request.get_json() if request.is_json else request.form.to_dict()
    dept_id = data.get('department_id') if data.get('department_id') != '' else nurse['department_id']

    query = """
        UPDATE nurses SET
            full_name = %s, phone = %s, department_id = %s, shift = %s, availability = %s
        WHERE id = %s
    """
    params = (
        data.get('full_name', nurse['full_name']),
        data.get('phone', nurse['phone']),
        dept_id,
        data.get('shift', nurse['shift']),
        data.get('availability', nurse['availability']),
        nurse_id
    )
    execute_query(query, params, commit=True)

    execute_query("UPDATE users SET full_name = %s WHERE id = %s", (data.get('full_name', nurse['full_name']), nurse['user_id']), commit=True)

    return jsonify({"message": "Nurse updated successfully"}), 200


@nurses_bp.route('/<int:nurse_id>/delete', methods=['POST', 'DELETE'])
@login_required(roles=['Admin'])
def delete_nurse(nurse_id):
    nurse = execute_query("SELECT * FROM nurses WHERE id = %s", (nurse_id,), fetch_one=True)
    if not nurse:
        return jsonify({"error": "Nurse not found"}), 404

    execute_query("UPDATE nurses SET is_deleted = 1, deleted_at = NOW() WHERE id = %s", (nurse_id,), commit=True)
    execute_query("UPDATE users SET is_deleted = 1 WHERE id = %s", (nurse['user_id'],), commit=True)

    return jsonify({"message": "Nurse profile deactivated successfully"}), 200


@nurses_bp.route('/<int:nurse_id>/activate', methods=['POST'])
@login_required(roles=['Admin'])
def activate_nurse(nurse_id):
    nurse = execute_query("SELECT * FROM nurses WHERE id = %s", (nurse_id,), fetch_one=True)
    if not nurse:
        return jsonify({"error": "Nurse not found"}), 404

    execute_query("UPDATE nurses SET is_deleted = 0, deleted_at = NULL WHERE id = %s", (nurse_id,), commit=True)
    execute_query("UPDATE users SET is_deleted = 0 WHERE id = %s", (nurse['user_id'],), commit=True)

    return jsonify({"message": "Nurse profile activated successfully"}), 200
