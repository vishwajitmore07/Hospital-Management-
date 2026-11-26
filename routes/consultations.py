from flask import Blueprint, request, jsonify, session
from database import execute_query
from routes.auth import login_required

consultations_bp = Blueprint('consultations', __name__)

@consultations_bp.route('/', methods=['GET'])
@login_required(roles=['Admin', 'Doctor', 'Nurse'])
def list_consultations():
    patient_id = request.args.get('patient_id')
    doctor_id = request.args.get('doctor_id')

    sql = "SELECT * FROM consultations WHERE 1=1"
    params = []
    if patient_id:
        sql += " AND patient_id = %s"
        params.append(patient_id)
    if doctor_id:
        sql += " AND doctor_id = %s"
        params.append(doctor_id)

    sql += " ORDER BY id DESC"
    consultations = execute_query(sql, tuple(params), fetch_all=True)
    return jsonify({"consultations": consultations or []}), 200


@consultations_bp.route('/follow-ups', methods=['GET'])
@login_required(roles=['Admin', 'Doctor', 'Nurse'])
def get_follow_ups():
    sql = """
        SELECT * FROM consultations 
        WHERE follow_up_date IS NOT NULL 
          AND follow_up_date != '' 
          AND follow_up_date != 'None'
        ORDER BY id DESC
    """
    follow_ups = execute_query(sql, fetch_all=True)
    return jsonify({"follow_ups": follow_ups or []}), 200


@consultations_bp.route('/<int:consultation_id>', methods=['GET'])
@login_required(roles=['Admin', 'Doctor', 'Nurse'])
def get_consultation(consultation_id):
    c = execute_query("SELECT * FROM consultations WHERE id = %s", (consultation_id,), fetch_one=True)
    if not c:
        return jsonify({"error": "Consultation record not found"}), 404
    return jsonify({"consultation": c}), 200


@consultations_bp.route('/', methods=['POST'])
@consultations_bp.route('/create', methods=['POST'])
@consultations_bp.route('/finalize', methods=['POST'])
@login_required(roles=['Admin', 'Doctor'])
def create_consultation():
    data = request.get_json() if request.is_json else request.form.to_dict()

    appointment_id = data.get('appointment_id')
    diagnosis = data.get('diagnosis', '').strip()
    medications = data.get('medications', '').strip()

    if not diagnosis:
        return jsonify({"error": "Diagnosis is required"}), 400

    appt = None
    if appointment_id:
        appt = execute_query("SELECT * FROM appointments WHERE id = %s", (appointment_id,), fetch_one=True)

    patient_id = data.get('patient_id') or (appt['patient_id'] if appt else None)
    if not patient_id:
        return jsonify({"error": "Patient context is missing"}), 400

    patient = execute_query("SELECT * FROM patients WHERE id = %s", (patient_id,), fetch_one=True)
    if not patient:
        return jsonify({"error": "Patient not found"}), 404

    # Determine doctor
    doc_id = data.get('doctor_id')
    doc_name = session.get('full_name', 'Doctor')
    if not doc_id:
        doc_user = execute_query("SELECT id, full_name FROM doctors WHERE user_id = %s AND is_deleted = 0", (session.get('user_id'),), fetch_one=True)
        if doc_user:
            doc_id = doc_user['id']
            doc_name = doc_user['full_name']
        else:
            first_doc = execute_query("SELECT id, full_name FROM doctors WHERE is_deleted = 0 LIMIT 1", fetch_one=True)
            if first_doc:
                doc_id = first_doc['id']
                doc_name = first_doc['full_name']
            else:
                return jsonify({"error": "No active doctor found for consultation"}), 400

    query = """
        INSERT INTO consultations (
            appointment_id, patient_id, doctor_id, patient_name, doctor_name,
            age, gender, phone, complaint, diagnosis, clinical_notes,
            treatment_plan, medications, recommended_tests, follow_up_date
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """
    params = (
        appointment_id or 0, patient['id'], doc_id, patient['full_name'], doc_name,
        patient.get('age', 0), patient.get('gender', ''), patient.get('phone', ''),
        data.get('complaint', appt['complaint'] if appt else ''),
        diagnosis, data.get('clinical_notes', ''), data.get('treatment_plan', ''),
        medications or 'As prescribed', data.get('recommended_tests', ''),
        data.get('follow_up_date', '')
    )
    consultation_id = execute_query(query, params, commit=True)

    # Update appointment status to Completed if appointment_id provided
    if appointment_id:
        execute_query(
            "UPDATE appointments SET status = 'Completed', diagnosis = %s, medications = %s, follow_up_date = %s WHERE id = %s",
            (diagnosis, medications, data.get('follow_up_date', ''), appointment_id),
            commit=True
        )

    # Post system notification
    execute_query(
        "INSERT INTO notifications (title, message, type, patient_name, doctor_name, follow_up_date) VALUES (%s, %s, %s, %s, %s, %s)",
        (
            f"New Consultation completed for {patient['full_name']}",
            f"Diagnosis: {diagnosis}. Attending: Dr. {doc_name}",
            "appointment", patient['full_name'], doc_name, data.get('follow_up_date', '')
        ),
        commit=True
    )

    return jsonify({"message": "Consultation finalized successfully", "consultation_id": consultation_id}), 201


@consultations_bp.route('/<int:consultation_id>/follow-up-remark', methods=['POST', 'PUT'])
@login_required(roles=['Admin', 'Nurse'])
def save_follow_up_remark(consultation_id):
    c = execute_query("SELECT * FROM consultations WHERE id = %s", (consultation_id,), fetch_one=True)
    if not c:
        return jsonify({"error": "Consultation not found"}), 404

    data = request.get_json() if request.is_json else request.form.to_dict()
    remark = data.get('follow_up_remark', '').strip()

    if not remark:
        return jsonify({"error": "Follow-up remark text is required"}), 400

    author = session.get('full_name', 'Nurse Station')

    query = """
        UPDATE consultations SET
            follow_up_remark = %s,
            remark_author = %s,
            remark_updated_at = NOW()
        WHERE id = %s
    """
    execute_query(query, (remark, author, consultation_id), commit=True)

    # Create notification
    execute_query(
        "INSERT INTO notifications (title, message, type, patient_name, doctor_name) VALUES (%s, %s, %s, %s, %s)",
        (
            f"Follow-up remark added for {c['patient_name']} by Nurse {author}",
            f"Remark: {remark}",
            "system", c['patient_name'], c['doctor_name']
        ),
        commit=True
    )

    return jsonify({"message": "Follow-up remark logged successfully"}), 200
