from flask import Blueprint, request, jsonify
import time
from database import execute_query
from routes.auth import login_required

appointments_bp = Blueprint('appointments', __name__)

@appointments_bp.route('/', methods=['GET'])
@login_required(roles=['Admin', 'Doctor', 'Nurse'])
def list_appointments():
    status = request.args.get('status')
    doctor_id = request.args.get('doctor_id')
    patient_id = request.args.get('patient_id')

    sql = """
        SELECT a.*, p.full_name as p_name, d.full_name as d_name
        FROM appointments a
        LEFT JOIN patients p ON a.patient_id = p.id
        LEFT JOIN doctors d ON a.assigned_doctor_id = d.id
        WHERE 1=1
    """
    params = []

    if status:
        sql += " AND a.status = %s"
        params.append(status)
    if doctor_id:
        sql += " AND a.assigned_doctor_id = %s"
        params.append(doctor_id)
    if patient_id:
        sql += " AND a.patient_id = %s"
        params.append(patient_id)

    sql += " ORDER BY a.id DESC"
    appointments = execute_query(sql, tuple(params), fetch_all=True)
    return jsonify({"appointments": appointments or []}), 200


@appointments_bp.route('/queue', methods=['GET'])
@login_required(roles=['Admin', 'Doctor', 'Nurse'])
def get_queue():
    sql = """
        SELECT a.*, p.full_name as patient_name, d.full_name as doctor_name
        FROM appointments a
        LEFT JOIN patients p ON a.patient_id = p.id
        LEFT JOIN doctors d ON a.assigned_doctor_id = d.id
        WHERE a.status IN ('Waiting', 'Assigned', 'In Progress')
        ORDER BY a.id ASC
    """
    queue = execute_query(sql, fetch_all=True)
    return jsonify({"queue": queue or []}), 200


@appointments_bp.route('/', methods=['POST'])
@appointments_bp.route('/create', methods=['POST'])
@login_required(roles=['Admin', 'Doctor', 'Nurse'])
def create_appointment():
    data = request.get_json() if request.is_json else request.form.to_dict()

    patient_id = data.get('patient_id')
    complaint = data.get('complaint', '').strip()

    if not patient_id or not complaint:
        return jsonify({"error": "Patient selection and chief complaint are required"}), 400

    patient = execute_query("SELECT * FROM patients WHERE id = %s", (patient_id,), fetch_one=True)
    if not patient:
        return jsonify({"error": "Selected patient does not exist"}), 404

    # Generate token
    token = f"HV-{int(time.time()) % 10000:04d}"

    doc_id = data.get('assigned_doctor_id') or None
    doc_name = None
    if doc_id:
        doc = execute_query("SELECT full_name FROM doctors WHERE id = %s", (doc_id,), fetch_one=True)
        if doc:
            doc_name = doc['full_name']

    status = 'Assigned' if doc_id else 'Waiting'

    query = """
        INSERT INTO appointments (
            token, patient_id, patient_name, age, gender, phone, complaint,
            reason_for_visit, status, assigned_doctor_id, assigned_doctor_name,
            type, appointment_time, bp, heart_rate, temperature, spo2
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """
    params = (
        token, patient['id'], patient['full_name'], patient.get('age', 0),
        patient.get('gender', 'Unknown'), patient.get('phone', ''),
        complaint, data.get('reason_for_visit', complaint), status,
        doc_id, doc_name, data.get('type', 'Consultation'),
        data.get('appointment_time') or 'Today', data.get('bp', ''),
        data.get('heart_rate', ''), data.get('temperature', ''), data.get('spo2', '')
    )
    appointment_id = execute_query(query, params, commit=True)

    return jsonify({"message": "Appointment created successfully", "appointment_id": appointment_id, "token": token}), 201


@appointments_bp.route('/<int:appointment_id>/update', methods=['POST', 'PUT'])
@login_required(roles=['Admin', 'Doctor', 'Nurse'])
def update_appointment(appointment_id):
    appt = execute_query("SELECT * FROM appointments WHERE id = %s", (appointment_id,), fetch_one=True)
    if not appt:
        return jsonify({"error": "Appointment not found"}), 404

    data = request.get_json() if request.is_json else request.form.to_dict()

    doc_id = data.get('assigned_doctor_id', appt['assigned_doctor_id'])
    doc_name = appt['assigned_doctor_name']
    if doc_id and doc_id != appt['assigned_doctor_id']:
        doc = execute_query("SELECT full_name FROM doctors WHERE id = %s", (doc_id,), fetch_one=True)
        if doc:
            doc_name = doc['full_name']

    query = """
        UPDATE appointments SET
            status = %s, assigned_doctor_id = %s, assigned_doctor_name = %s,
            bp = %s, heart_rate = %s, temperature = %s, spo2 = %s,
            diagnosis = %s, medications = %s, follow_up_date = %s
        WHERE id = %s
    """
    params = (
        data.get('status', appt['status']),
        doc_id,
        doc_name,
        data.get('bp', appt['bp']),
        data.get('heart_rate', appt['heart_rate']),
        data.get('temperature', appt['temperature']),
        data.get('spo2', appt['spo2']),
        data.get('diagnosis', appt['diagnosis']),
        data.get('medications', appt['medications']),
        data.get('follow_up_date', appt['follow_up_date']),
        appointment_id
    )
    execute_query(query, params, commit=True)

    return jsonify({"message": "Appointment updated successfully"}), 200


@appointments_bp.route('/<int:appointment_id>/vitals', methods=['POST', 'PUT'])
@login_required(roles=['Admin', 'Nurse', 'Doctor'])
def update_vitals(appointment_id):
    appt = execute_query("SELECT * FROM appointments WHERE id = %s", (appointment_id,), fetch_one=True)
    if not appt:
        return jsonify({"error": "Appointment not found"}), 404

    data = request.get_json() if request.is_json else request.form.to_dict()

    bp = data.get('bp', '').strip()
    temperature = data.get('temperature', '').strip()
    spo2 = data.get('spo2', '').strip()
    heart_rate = (data.get('pulse_rate') or data.get('heart_rate') or appt.get('heart_rate') or '').strip()

    doc_id = data.get('assigned_doctor_id') or appt.get('assigned_doctor_id')
    doc_name = appt.get('assigned_doctor_name')
    if doc_id:
        doc = execute_query("SELECT full_name FROM doctors WHERE id = %s", (doc_id,), fetch_one=True)
        if doc:
            doc_name = doc['full_name']

    status = appt.get('status', 'Waiting')
    if status == 'Waiting' and doc_id:
        status = 'Assigned'

    from flask import session
    nurse_name = session.get('full_name') or appt.get('assigned_by_nurse_name') or 'Nurse Station'

    query = """
        UPDATE appointments SET
            bp = %s,
            temperature = %s,
            spo2 = %s,
            heart_rate = %s,
            assigned_doctor_id = %s,
            assigned_doctor_name = %s,
            assigned_by_nurse_name = %s,
            status = %s,
            triaged_at = NOW()
        WHERE id = %s
    """
    params = (
        bp or appt.get('bp', ''),
        temperature or appt.get('temperature', ''),
        spo2 or appt.get('spo2', ''),
        heart_rate,
        doc_id,
        doc_name,
        nurse_name,
        status,
        appointment_id
    )
    execute_query(query, params, commit=True)

    return jsonify({"message": "Patient vitals recorded and routed successfully"}), 200


@appointments_bp.route('/<int:appointment_id>/delete', methods=['POST', 'DELETE'])
@login_required(roles=['Admin', 'Nurse'])
def delete_appointment(appointment_id):
    appt = execute_query("SELECT * FROM appointments WHERE id = %s", (appointment_id,), fetch_one=True)
    if not appt:
        return jsonify({"error": "Appointment not found"}), 404

    execute_query("DELETE FROM appointments WHERE id = %s", (appointment_id,), commit=True)
    return jsonify({"message": "Appointment cancelled/deleted"}), 200
