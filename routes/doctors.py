from flask import Blueprint, request, jsonify
from werkzeug.security import generate_password_hash
from database import execute_query
from routes.auth import login_required

doctors_bp = Blueprint('doctors', __name__)

@doctors_bp.route('/', methods=['GET'])
@login_required(roles=['Admin', 'Doctor', 'Nurse'])
def list_doctors():
    query = """
        SELECT d.*, dept.name as department_name, u.email as user_email
        FROM doctors d
        LEFT JOIN departments dept ON d.department_id = dept.id
        JOIN users u ON d.user_id = u.id
        WHERE d.is_deleted = 0
        ORDER BY d.id DESC
    """
    doctors = execute_query(query, fetch_all=True)
    return jsonify({"doctors": doctors or []}), 200


@doctors_bp.route('/<int:doctor_id>', methods=['GET'])
@login_required(roles=['Admin', 'Doctor', 'Nurse'])
def get_doctor(doctor_id):
    query = """
        SELECT d.*, dept.name as department_name 
        FROM doctors d 
        LEFT JOIN departments dept ON d.department_id = dept.id 
        WHERE d.id = %s AND d.is_deleted = 0
    """
    doctor = execute_query(query, (doctor_id,), fetch_one=True)
    if not doctor:
        return jsonify({"error": "Doctor profile not found"}), 404
    return jsonify({"doctor": doctor}), 200


@doctors_bp.route('/', methods=['POST'])
@doctors_bp.route('/create', methods=['POST'])
@login_required(roles=['Admin'])
def create_doctor():
    data = request.get_json() if request.is_json else request.form.to_dict()

    email = data.get('email', '').strip().lower()
    password = data.get('password', '').strip()
    confirm_password = data.get('confirm_password', '').strip()
    full_name = data.get('full_name', '').strip()
    phone = data.get('phone', '').strip()
    specialization = data.get('specialization', '').strip()
    qualification = data.get('qualification', '').strip()
    experience = data.get('experience', '').strip()
    working_shift = data.get('working_shift') or data.get('shift') or 'Morning'

    if not email or not full_name or not phone:
        return jsonify({"error": "Full Name, Email, and Phone Number are required"}), 400

    if not password or len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters long"}), 400

    if password != confirm_password:
        return jsonify({"error": "Password and Confirm Password do not match"}), 400

    # Email uniqueness check
    existing_user = execute_query("SELECT id FROM users WHERE LOWER(email) = %s", (email,), fetch_one=True)
    if existing_user:
        return jsonify({"error": "A user with this email address already exists"}), 400

    pw_hash = generate_password_hash(password)

    # Insert user
    user_id = execute_query(
        "INSERT INTO users (email, password_hash, role, full_name) VALUES (%s, %s, %s, %s)",
        (email, pw_hash, "Doctor", full_name),
        commit=True
    )

    # Insert doctor profile
    dept_id = data.get('department_id') or None
    query = """
        INSERT INTO doctors (
            user_id, full_name, email, phone, department_id, specialization,
            qualification, experience, room_number, working_shift, weekly_off,
            consultation_timings, availability, languages, biography
        ) VALUES (
            %s, %s, %s, %s, %s, %s,
            %s, %s, %s, %s, %s,
            %s, %s, %s, %s
        )
    """
    params = (
        user_id, full_name, email, phone, dept_id, specialization,
        qualification, experience, data.get('room_number', ''),
        working_shift, data.get('weekly_off', 'Sunday'),
        data.get('consultation_timings', '9:00 AM - 5:00 PM'),
        data.get('availability', 'Available'), data.get('languages', 'English'),
        data.get('biography', '')
    )
    doctor_id = execute_query(query, params, commit=True)

    return jsonify({"message": "Doctor created successfully", "doctor_id": doctor_id, "user_id": user_id}), 201


@doctors_bp.route('/<int:doctor_id>/update', methods=['POST', 'PUT'])
@login_required(roles=['Admin', 'Doctor'])
def update_doctor(doctor_id):
    doctor = execute_query("SELECT * FROM doctors WHERE id = %s AND is_deleted = 0", (doctor_id,), fetch_one=True)
    if not doctor:
        return jsonify({"error": "Doctor not found"}), 404

    data = request.get_json() if request.is_json else request.form.to_dict()
    dept_id = data.get('department_id') if data.get('department_id') != '' else doctor['department_id']
    working_shift = data.get('working_shift') or data.get('shift') or doctor['working_shift']

    query = """
        UPDATE doctors SET
            full_name = %s, phone = %s, department_id = %s, specialization = %s,
            qualification = %s, experience = %s, room_number = %s, working_shift = %s,
            weekly_off = %s, consultation_timings = %s, availability = %s, languages = %s
        WHERE id = %s
    """
    params = (
        data.get('full_name', doctor['full_name']),
        data.get('phone', doctor['phone']),
        dept_id,
        data.get('specialization', doctor['specialization']),
        data.get('qualification', doctor['qualification']),
        data.get('experience', doctor['experience']),
        data.get('room_number', doctor['room_number']),
        working_shift,
        data.get('weekly_off', doctor['weekly_off']),
        data.get('consultation_timings', doctor['consultation_timings']),
        data.get('availability', doctor['availability']),
        data.get('languages', doctor['languages']),
        doctor_id
    )
    execute_query(query, params, commit=True)

    execute_query("UPDATE users SET full_name = %s WHERE id = %s", (data.get('full_name', doctor['full_name']), doctor['user_id']), commit=True)

    return jsonify({"message": "Doctor updated successfully"}), 200


@doctors_bp.route('/<int:doctor_id>/delete', methods=['POST', 'DELETE'])
@login_required(roles=['Admin'])
def delete_doctor(doctor_id):
    doctor = execute_query("SELECT * FROM doctors WHERE id = %s", (doctor_id,), fetch_one=True)
    if not doctor:
        return jsonify({"error": "Doctor not found"}), 404

    execute_query("UPDATE doctors SET is_deleted = 1, deleted_at = NOW() WHERE id = %s", (doctor_id,), commit=True)
    execute_query("UPDATE users SET is_deleted = 1 WHERE id = %s", (doctor['user_id'],), commit=True)

    return jsonify({"message": "Doctor profile deactivated successfully"}), 200


@doctors_bp.route('/<int:doctor_id>/activate', methods=['POST'])
@login_required(roles=['Admin'])
def activate_doctor(doctor_id):
    doctor = execute_query("SELECT * FROM doctors WHERE id = %s", (doctor_id,), fetch_one=True)
    if not doctor:
        return jsonify({"error": "Doctor not found"}), 404

    execute_query("UPDATE doctors SET is_deleted = 0, deleted_at = NULL WHERE id = %s", (doctor_id,), commit=True)
    execute_query("UPDATE users SET is_deleted = 0 WHERE id = %s", (doctor['user_id'],), commit=True)

    return jsonify({"message": "Doctor profile activated successfully"}), 200
