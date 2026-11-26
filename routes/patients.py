from flask import Blueprint, request, jsonify, session
from database import execute_query
from routes.auth import login_required

patients_bp = Blueprint('patients', __name__)

@patients_bp.route('/', methods=['GET'])
@login_required(roles=['Admin', 'Doctor', 'Nurse'])
def list_patients():
    search = request.args.get('search', '').strip()
    if search:
        query = """
            SELECT * FROM patients 
            WHERE full_name LIKE %s OR phone LIKE %s OR email LIKE %s OR blood_group LIKE %s
            ORDER BY id DESC
        """
        term = f"%{search}%"
        patients = execute_query(query, (term, term, term, term), fetch_all=True)
    else:
        patients = execute_query("SELECT * FROM patients ORDER BY id DESC", fetch_all=True)
    
    return jsonify({"patients": patients or []}), 200


@patients_bp.route('/<int:patient_id>', methods=['GET'])
@login_required(roles=['Admin', 'Doctor', 'Nurse'])
def get_patient(patient_id):
    patient = execute_query("SELECT * FROM patients WHERE id = %s", (patient_id,), fetch_one=True)
    if not patient:
        return jsonify({"error": "Patient not found"}), 404
    return jsonify({"patient": patient}), 200


@patients_bp.route('/', methods=['POST'])
@patients_bp.route('/create', methods=['POST'])
@login_required(roles=['Admin', 'Doctor', 'Nurse'])
def create_patient():
    data = request.get_json() if request.is_json else request.form.to_dict()
    
    full_name = data.get('full_name', '').strip()
    phone = data.get('phone', '').strip()
    
    if not full_name or not phone:
        return jsonify({"error": "Full Name and Phone Number are required"}), 400

    allergies = data.get('allergies', '').strip()
    current_medication = data.get('current_medication', '').strip()
    medical_history = data.get('medical_history', '').strip()
    describe_problem = data.get('describe_problem', '').strip()

    query = """
        INSERT INTO patients (
            full_name, email, phone, age, gender, date_of_birth, marital_status,
            education, occupation, parents_occupation, blood_group, allergies,
            current_medication, medical_history, address, reason_for_visit,
            symptoms, history_present_illness, past_history, menstrual_history,
            emergency_contact_name, emergency_contact_phone, emergency_contact_relation,
            weight, height
        ) VALUES (
            %s, %s, %s, %s, %s, %s, %s,
            %s, %s, %s, %s, %s,
            %s, %s, %s, %s,
            %s, %s, %s, %s,
            %s, %s, %s,
            %s, %s
        )
    """
    params = (
        full_name, data.get('email'), phone, data.get('age') or None,
        data.get('gender'), data.get('date_of_birth'), data.get('marital_status'),
        data.get('education'), data.get('occupation'), data.get('parents_occupation'),
        data.get('blood_group'), allergies, current_medication,
        medical_history, data.get('address'), describe_problem,
        describe_problem, data.get('history_present_illness'), data.get('past_history'),
        data.get('menstrual_history'), data.get('emergency_contact_name', ''),
        data.get('emergency_contact_phone', ''), data.get('emergency_contact_relation', ''),
        data.get('weight'), data.get('height')
    )

    patient_id = execute_query(query, params, commit=True)

    # Auto-create initial walk-in visit token for triage & vitals queue
    import time
    token = f"HV-{int(time.time()) % 10000:04d}"
    complaint = describe_problem or data.get('reason_for_visit') or "Patient Intake & Registration"
    appt_query = """
        INSERT INTO appointments (
            token, patient_id, patient_name, age, gender, phone, complaint,
            reason_for_visit, status, type, appointment_time
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'Waiting', 'Walk-in', 'Today')
    """
    appt_params = (
        token, patient_id, full_name, data.get('age') or 0,
        data.get('gender', 'Unknown'), phone, complaint, complaint
    )
    execute_query(appt_query, appt_params, commit=True)

    return jsonify({"message": "Patient registered successfully", "patient_id": patient_id, "token": token}), 201


@patients_bp.route('/<int:patient_id>/update', methods=['POST', 'PUT'])
@login_required(roles=['Admin', 'Doctor', 'Nurse'])
def update_patient(patient_id):
    patient = execute_query("SELECT * FROM patients WHERE id = %s", (patient_id,), fetch_one=True)
    if not patient:
        return jsonify({"error": "Patient not found"}), 404

    data = request.get_json() if request.is_json else request.form.to_dict()

    query = """
        UPDATE patients SET
            full_name = %s, email = %s, phone = %s, age = %s, gender = %s,
            date_of_birth = %s, marital_status = %s, blood_group = %s,
            allergies = %s, current_medication = %s, medical_history = %s,
            address = %s, emergency_contact_name = %s, emergency_contact_phone = %s,
            emergency_contact_relation = %s, weight = %s, height = %s
        WHERE id = %s
    """
    params = (
        data.get('full_name', patient['full_name']),
        data.get('email', patient['email']),
        data.get('phone', patient['phone']),
        data.get('age', patient['age']),
        data.get('gender', patient['gender']),
        data.get('date_of_birth', patient['date_of_birth']),
        data.get('marital_status', patient['marital_status']),
        data.get('blood_group', patient['blood_group']),
        data.get('allergies', patient['allergies']),
        data.get('current_medication', patient['current_medication']),
        data.get('medical_history', patient['medical_history']),
        data.get('address', patient['address']),
        data.get('emergency_contact_name', patient['emergency_contact_name']),
        data.get('emergency_contact_phone', patient['emergency_contact_phone']),
        data.get('emergency_contact_relation', patient['emergency_contact_relation']),
        data.get('weight', patient['weight']),
        data.get('height', patient['height']),
        patient_id
    )

    execute_query(query, params, commit=True)
    return jsonify({"message": "Patient updated successfully"}), 200


@patients_bp.route('/<int:patient_id>/delete', methods=['POST', 'DELETE'])
@login_required(roles=['Admin'])
def delete_patient(patient_id):
    patient = execute_query("SELECT * FROM patients WHERE id = %s", (patient_id,), fetch_one=True)
    if not patient:
        return jsonify({"error": "Patient not found"}), 404

    execute_query("DELETE FROM patients WHERE id = %s", (patient_id,), commit=True)
    return jsonify({"message": "Patient record deleted successfully"}), 200
