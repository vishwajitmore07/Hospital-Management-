from flask import Blueprint, request, jsonify
from database import execute_query
from routes.auth import login_required

departments_bp = Blueprint('departments', __name__)

@departments_bp.route('/', methods=['GET'])
@login_required(roles=['Admin', 'Doctor', 'Nurse'])
def list_departments():
    depts = execute_query("SELECT * FROM departments ORDER BY name ASC", fetch_all=True)
    return jsonify({"departments": depts or []}), 200


@departments_bp.route('/', methods=['POST'])
@departments_bp.route('/create', methods=['POST'])
@login_required(roles=['Admin'])
def create_department():
    data = request.get_json() if request.is_json else request.form.to_dict()

    name = data.get('name', '').strip()
    room_number = data.get('room_number', '').strip()

    if not name or not room_number:
        return jsonify({"error": "Department Name and Room Number are required"}), 400

    existing = execute_query("SELECT id FROM departments WHERE LOWER(name) = %s", (name.lower(),), fetch_one=True)
    if existing:
        return jsonify({"error": "Department with this name already exists"}), 400

    did = execute_query("INSERT INTO departments (name, room_number) VALUES (%s, %s)", (name, room_number), commit=True)
    return jsonify({"message": "Department created successfully", "department_id": did}), 201


@departments_bp.route('/<int:dept_id>/delete', methods=['POST', 'DELETE'])
@login_required(roles=['Admin'])
def delete_department(dept_id):
    execute_query("DELETE FROM departments WHERE id = %s", (dept_id,), commit=True)
    return jsonify({"message": "Department deleted successfully"}), 200
