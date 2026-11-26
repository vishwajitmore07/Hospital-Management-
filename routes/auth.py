from functools import wraps
from flask import Blueprint, request, render_template, redirect, url_for, session, jsonify
from werkzeug.security import check_password_hash, generate_password_hash
from database import execute_query
from config import Config

auth_bp = Blueprint('auth', __name__)

def login_required(roles=None):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user_id' not in session:
                if request.is_json or request.path.startswith('/api/'):
                    return jsonify({"error": "Unauthorized session"}), 401
                return redirect(url_for('auth.login_page'))

            user_role = session.get('role')
            if roles and user_role not in roles:
                if request.is_json or request.path.startswith('/api/'):
                    return jsonify({"error": "Access forbidden: insufficient role permissions"}), 403
                
                # Role redirection guard
                if user_role == 'Admin':
                    return redirect(url_for('auth.admin_dashboard'))
                elif user_role == 'Nurse':
                    return redirect(url_for('auth.nurse_dashboard'))
                else:
                    return redirect(url_for('auth.doctor_dashboard'))

            return f(*args, **kwargs)
        return decorated_function
    return decorator


@auth_bp.route('/login', methods=['GET'])
def login_page():
    if 'user_id' in session:
        role = session.get('role')
        if role == 'Admin':
            return redirect(url_for('auth.admin_dashboard'))
        elif role == 'Nurse':
            return redirect(url_for('auth.nurse_dashboard'))
        else:
            return redirect(url_for('auth.doctor_dashboard'))
    return render_template('login.html')


@auth_bp.route('/login', methods=['POST'])
@auth_bp.route('/api/auth/login', methods=['POST'])
def login_submit():
    if request.is_json:
        data = request.get_json() or {}
        email = data.get('email', '').strip().lower()
        password = data.get('password', '')
    else:
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')

    if not email or not password:
        if request.is_json:
            return jsonify({"error": "Please enter email and password"}), 400
        return render_template('login.html', error="Please enter email and password")

    # Look up user from MySQL
    user = execute_query(
        "SELECT * FROM users WHERE LOWER(email) = %s AND is_deleted = 0",
        (email,),
        fetch_one=True
    )

    # Initial Admin Bootstrap Check
    env_admin_email = (Config.INITIAL_ADMIN_EMAIL or 'admin@healthvision.com').strip().lower()
    env_admin_pass = (Config.INITIAL_ADMIN_PASSWORD or 'adminpassword123').strip()

    if not user and email == env_admin_email and password == env_admin_pass:
        # Check if an admin with this email exists
        existing_admin = execute_query("SELECT id FROM users WHERE LOWER(email) = %s", (env_admin_email,), fetch_one=True)
        if not existing_admin:
            pw_hash = generate_password_hash(env_admin_pass)
            execute_query(
                "INSERT INTO users (email, password_hash, role, full_name) VALUES (%s, %s, %s, %s)",
                (env_admin_email, pw_hash, "Admin", "HealthVision Admin"),
                commit=True
            )
            user = execute_query(
                "SELECT * FROM users WHERE LOWER(email) = %s AND is_deleted = 0",
                (env_admin_email,),
                fetch_one=True
            )

    if not user or not check_password_hash(user['password_hash'], password):
        if request.is_json:
            return jsonify({"error": "Invalid Email or Password"}), 401
        return render_template('login.html', error="Invalid Email or Password")

    # Regenerate & clear active session on successful login
    session.clear()
    session.permanent = True
    session['user_id'] = user['id']
    session['role'] = user['role']
    session['full_name'] = user['full_name']
    session['email'] = user['email']

    if user['role'] == 'Admin':
        redirect_url = url_for('auth.admin_dashboard')
    elif user['role'] == 'Nurse':
        redirect_url = url_for('auth.nurse_dashboard')
    else:
        redirect_url = url_for('auth.doctor_dashboard')

    if request.is_json:
        return jsonify({
            "message": "Login Successful",
            "user": {
                "id": user['id'],
                "email": user['email'],
                "role": user['role'],
                "full_name": user['full_name']
            },
            "redirect_url": redirect_url
        }), 200

    return redirect(redirect_url)


@auth_bp.route('/logout', methods=['GET', 'POST'])
@auth_bp.route('/api/auth/logout', methods=['POST'])
def logout():
    session.clear()
    if request.is_json:
        return jsonify({"message": "Logout successful"}), 200
    return redirect(url_for('auth.login_page'))


@auth_bp.route('/api/auth/session', methods=['GET'])
def check_session():
    if 'user_id' in session:
        return jsonify({
            "authenticated": True,
            "user_id": session['user_id'],
            "role": session['role'],
            "full_name": session['full_name'],
            "email": session['email']
        }), 200
    return jsonify({"authenticated": False}), 200


@auth_bp.route('/setup-password', methods=['GET'])
def setup_password_page():
    return render_template('setup_password.html')


@auth_bp.route('/api/auth/setup-password', methods=['POST'])
def setup_password_submit():
    if request.is_json:
        data = request.get_json() or {}
        email = data.get('email', '').strip().lower()
        new_password = data.get('new_password', '')
    else:
        email = request.form.get('email', '').strip().lower()
        new_password = request.form.get('new_password', '')

    if not email or not new_password or len(new_password) < 6:
        msg = "Valid email and a password of at least 6 characters are required."
        if request.is_json:
            return jsonify({"error": msg}), 400
        return render_template('setup_password.html', error=msg)

    user = execute_query(
        "SELECT * FROM users WHERE LOWER(email) = %s AND is_deleted = 0",
        (email,),
        fetch_one=True
    )

    if not user:
        msg = "Staff email address not found in hospital registry."
        if request.is_json:
            return jsonify({"error": msg}), 404
        return render_template('setup_password.html', error=msg)

    is_unusable = user['password_hash'].startswith('unusable_') or not user['password_hash']
    is_admin = session.get('role') == 'Admin'

    if not is_unusable and not is_admin:
        msg = "Unauthorized password setup request. Admin authorization required."
        if request.is_json:
            return jsonify({"error": msg}), 403
        return render_template('setup_password.html', error=msg)

    pw_hash = generate_password_hash(new_password)
    execute_query(
        "UPDATE users SET password_hash = %s WHERE id = %s",
        (pw_hash, user['id']),
        commit=True
    )

    msg = "Password updated successfully! You can now log in."
    if request.is_json:
        return jsonify({"message": msg}), 200
    return render_template('login.html', success=msg)


# --- Dashboard Routes ---

@auth_bp.route('/dashboard/admin')
@auth_bp.route('/admin')
@login_required(roles=['Admin'])
def admin_dashboard():
    import datetime

    patients = execute_query("SELECT * FROM patients ORDER BY id DESC", fetch_all=True) or []
    doctors = execute_query("""
        SELECT d.*, dept.name as department_name, u.email as user_email
        FROM doctors d
        LEFT JOIN departments dept ON d.department_id = dept.id
        JOIN users u ON d.user_id = u.id
        WHERE d.is_deleted = 0
        ORDER BY d.id DESC
    """, fetch_all=True) or []
    nurses = execute_query("""
        SELECT n.*, dept.name as department_name, u.email as user_email
        FROM nurses n
        LEFT JOIN departments dept ON n.department_id = dept.id
        JOIN users u ON n.user_id = u.id
        WHERE n.is_deleted = 0
        ORDER BY n.id DESC
    """, fetch_all=True) or []
    departments = execute_query("SELECT * FROM departments ORDER BY name ASC", fetch_all=True) or []
    appointments = execute_query("""
        SELECT a.*, p.full_name as p_name, d.full_name as d_name
        FROM appointments a
        LEFT JOIN patients p ON a.patient_id = p.id
        LEFT JOIN doctors d ON a.assigned_doctor_id = d.id
        ORDER BY a.id DESC
    """, fetch_all=True) or []
    consultations = execute_query("""
        SELECT c.*, p.phone as p_phone, p.allergies, p.medical_history, p.blood_group, p.age, p.gender
        FROM consultations c
        LEFT JOIN patients p ON c.patient_id = p.id
        ORDER BY c.id DESC
    """, fetch_all=True) or []
    follow_ups = execute_query("""
        SELECT * FROM consultations 
        WHERE follow_up_date IS NOT NULL 
          AND follow_up_date != '' 
          AND follow_up_date != 'None'
        ORDER BY id DESC
    """, fetch_all=True) or []
    notifications = execute_query("SELECT * FROM notifications ORDER BY id DESC LIMIT 50", fetch_all=True) or []
    
    setting_rows = execute_query("SELECT setting_key, setting_value FROM global_settings", fetch_all=True) or []
    settings = {r['setting_key']: r['setting_value'] for r in setting_rows}

    # Enrich Doctors with consultation counts
    doc_consultation_counts = execute_query("SELECT doctor_id, COUNT(*) as c_count FROM consultations GROUP BY doctor_id", fetch_all=True) or []
    doc_count_map = {row['doctor_id']: row['c_count'] for row in doc_consultation_counts if row.get('doctor_id')}
    for doc in doctors:
        doc['consultation_count'] = doc_count_map.get(doc['id'], 0)

    # Enrich Nurses with triage activity counts
    def clean_person_name(name):
        if not name:
            return ""
        name = str(name).strip()
        for prefix in ['Nurse ', 'Dr. ', 'Dr ']:
            if name.lower().startswith(prefix.lower()):
                name = name[len(prefix):].strip()
        return name

    nurse_activity_counts = execute_query("SELECT assigned_by_nurse_name, COUNT(*) as n_count FROM appointments WHERE assigned_by_nurse_name IS NOT NULL AND assigned_by_nurse_name != '' GROUP BY assigned_by_nurse_name", fetch_all=True) or []
    nurse_count_map = {}
    for row in nurse_activity_counts:
        c_name = clean_person_name(row.get('assigned_by_nurse_name'))
        nurse_count_map[c_name] = nurse_count_map.get(c_name, 0) + row.get('n_count', 0)

    for nurse in nurses:
        c_nurse = clean_person_name(nurse['full_name'])
        nurse['activity_count'] = nurse_count_map.get(c_nurse, 0)

    # Departmental Analytics
    dept_analytics = execute_query("""
        SELECT dept.id, dept.name as dept_name,
               COUNT(DISTINCT d.id) as doctor_count,
               COUNT(DISTINCT c.id) as consultation_count
        FROM departments dept
        LEFT JOIN doctors d ON d.department_id = dept.id AND d.is_deleted = 0
        LEFT JOIN consultations c ON c.doctor_id = d.id
        GROUP BY dept.id, dept.name
        ORDER BY dept.name ASC
    """, fetch_all=True) or []

    # Timeframe-based metrics calculation
    now = datetime.datetime.now()
    today_date = now.date()
    week_start = (now - datetime.timedelta(days=now.weekday())).date()
    month_start = datetime.date(now.year, now.month, 1)

    def parse_rec_date(dt_val):
        if not dt_val:
            return None
        if isinstance(dt_val, (datetime.datetime, datetime.date)):
            return dt_val.date() if isinstance(dt_val, datetime.datetime) else dt_val
        if isinstance(dt_val, str):
            for fmt in ('%Y-%m-%d %H:%M:%S', '%Y-%m-%d', '%Y-%m-%d %H:%M:%S.%f'):
                try:
                    return datetime.datetime.strptime(dt_val.split('.')[0], fmt).date()
                except Exception:
                    pass
        return None

    timeframe_metrics = {}
    for tf in ['all', 'today', 'week', 'month']:
        tf_patients = [p for p in patients if tf == 'all' or (parse_rec_date(p.get('created_at')) and (
            parse_rec_date(p.get('created_at')) == today_date if tf == 'today' else
            parse_rec_date(p.get('created_at')) >= week_start if tf == 'week' else
            parse_rec_date(p.get('created_at')) >= month_start
        ))]

        tf_appts = [a for a in appointments if tf == 'all' or (parse_rec_date(a.get('created_at')) and (
            parse_rec_date(a.get('created_at')) == today_date if tf == 'today' else
            parse_rec_date(a.get('created_at')) >= week_start if tf == 'week' else
            parse_rec_date(a.get('created_at')) >= month_start
        ))]

        tf_consults = [c for c in consultations if tf == 'all' or (parse_rec_date(c.get('created_at')) and (
            parse_rec_date(c.get('created_at')) == today_date if tf == 'today' else
            parse_rec_date(c.get('created_at')) >= week_start if tf == 'week' else
            parse_rec_date(c.get('created_at')) >= month_start
        ))]

        timeframe_metrics[tf] = {
            "new_patients": len(tf_patients),
            "total_patients": len(patients),
            "total_appointments": len(tf_appts),
            "completed_appointments": sum(1 for a in tf_appts if a.get('status') == 'Completed'),
            "pending_appointments": sum(1 for a in tf_appts if a.get('status') in ('Waiting', 'Assigned', 'In Progress')),
            "total_consultations": len(tf_consults),
            "followups_scheduled": sum(1 for c in tf_consults if c.get('follow_up_date') and c.get('follow_up_date') != 'None'),
            "followups_logged": sum(1 for c in tf_consults if c.get('follow_up_remark')),
        }

    stats = {
        "total_patients": len(patients),
        "total_doctors": len(doctors),
        "active_doctors": sum(1 for d in doctors if d.get('availability') == 'Available' or not d.get('is_deleted')),
        "total_nurses": len(nurses),
        "active_nurses": len(nurses),
        "total_departments": len(departments),
        "total_appointments": len(appointments),
        "completed_appointments": sum(1 for a in appointments if a.get('status') == 'Completed'),
        "pending_appointments": sum(1 for a in appointments if a.get('status') in ('Waiting', 'Assigned', 'In Progress')),
        "total_consultations": len(consultations),
        "followups_scheduled": sum(1 for c in consultations if c.get('follow_up_date') and c.get('follow_up_date') != 'None'),
        "followups_logged": sum(1 for c in consultations if c.get('follow_up_remark')),
        "pending_consultations": sum(1 for a in appointments if a.get('status') in ('Waiting', 'Assigned', 'In Progress'))
    }

    return render_template(
        'admin_dashboard.html',
        user_name=session.get('full_name'),
        role=session.get('role'),
        stats=stats,
        patients=patients,
        doctors=doctors,
        nurses=nurses,
        departments=departments,
        dept_analytics=dept_analytics,
        appointments=appointments,
        consultations=consultations,
        follow_ups=follow_ups,
        notifications=notifications,
        settings=settings,
        timeframe_metrics=timeframe_metrics,
        now_str=now.strftime('%Y-%m-%d %H:%M:%S')
    )


@auth_bp.route('/dashboard/doctor')
@auth_bp.route('/doctor')
@login_required(roles=['Doctor'])
def doctor_dashboard():
    user_id = session.get('user_id')
    doc = execute_query("SELECT * FROM doctors WHERE user_id = %s AND is_deleted = 0", (user_id,), fetch_one=True)
    doc_id = doc['id'] if doc else None

    import datetime
    today_str = datetime.date.today().strftime('%Y-%m-%d')

    import datetime
    today_str = datetime.date.today().strftime('%Y-%m-%d')

    if doc_id:
        my_appointments = execute_query("""
            SELECT a.*, p.full_name as p_name, p.phone as p_phone, p.allergies, p.medical_history, p.blood_group, p.age, p.gender, p.emergency_contact_name, p.emergency_contact_phone
            FROM appointments a
            LEFT JOIN patients p ON a.patient_id = p.id
            WHERE a.assigned_doctor_id = %s 
              AND (a.status IS NULL OR a.status != 'Completed')
            ORDER BY a.id DESC
        """, (doc_id,), fetch_all=True) or []
        my_consultations = execute_query("""
            SELECT c.*, p.phone as p_phone, p.allergies, p.medical_history, p.blood_group, p.age, p.gender
            FROM consultations c
            LEFT JOIN patients p ON c.patient_id = p.id
            WHERE c.doctor_id = %s 
            ORDER BY c.id DESC
        """, (doc_id,), fetch_all=True) or []
        today_follow_ups = execute_query("""
            SELECT c.*, p.phone as p_phone, p.allergies, p.medical_history, p.blood_group, p.age, p.gender
            FROM consultations c
            LEFT JOIN patients p ON c.patient_id = p.id
            WHERE c.doctor_id = %s 
              AND c.follow_up_date = %s
            ORDER BY c.id DESC
        """, (doc_id, today_str), fetch_all=True) or []
    else:
        my_appointments = execute_query("""
            SELECT a.*, p.full_name as p_name, p.phone as p_phone, p.allergies, p.medical_history, p.blood_group, p.age, p.gender, p.emergency_contact_name, p.emergency_contact_phone
            FROM appointments a
            LEFT JOIN patients p ON a.patient_id = p.id
            WHERE (a.status IS NULL OR a.status != 'Completed')
            ORDER BY a.id DESC
        """, fetch_all=True) or []
        my_consultations = execute_query("""
            SELECT c.*, p.phone as p_phone, p.allergies, p.medical_history, p.blood_group, p.age, p.gender
            FROM consultations c
            LEFT JOIN patients p ON c.patient_id = p.id
            ORDER BY c.id DESC
        """, fetch_all=True) or []
        today_follow_ups = execute_query("""
            SELECT c.*, p.phone as p_phone, p.allergies, p.medical_history, p.blood_group, p.age, p.gender
            FROM consultations c
            LEFT JOIN patients p ON c.patient_id = p.id
            WHERE c.follow_up_date = %s
            ORDER BY c.id DESC
        """, (today_str,), fetch_all=True) or []

    patients = execute_query("SELECT * FROM patients ORDER BY id DESC", fetch_all=True) or []
    notifications = execute_query("SELECT * FROM notifications ORDER BY id DESC LIMIT 50", fetch_all=True) or []

    stats = {
        "my_patients_count": len(set(a['patient_id'] for a in my_appointments if 'patient_id' in a)),
        "my_appointments_count": len(my_appointments),
        "pending_consultations": len(my_appointments),
        "completed_consultations": len(my_consultations)
    }

    return render_template(
        'doctor_dashboard.html',
        user_name=session.get('full_name'),
        role=session.get('role'),
        doctor=doc,
        stats=stats,
        appointments=my_appointments,
        my_appointments=my_appointments,
        consultations=my_consultations,
        my_consultations=my_consultations,
        follow_ups=today_follow_ups,
        today_follow_ups=today_follow_ups,
        patients=patients,
        notifications=notifications
    )


@auth_bp.route('/dashboard/nurse')
@auth_bp.route('/nurse')
@login_required(roles=['Nurse'])
def nurse_dashboard():
    patients = execute_query("SELECT * FROM patients ORDER BY id DESC", fetch_all=True) or []
    doctors = execute_query("""
        SELECT d.*, dept.name as department_name
        FROM doctors d
        LEFT JOIN departments dept ON d.department_id = dept.id
        WHERE d.is_deleted = 0 ORDER BY d.full_name ASC
    """, fetch_all=True) or []
    appointments = execute_query("""
        SELECT a.*, p.full_name as p_name, d.full_name as d_name
        FROM appointments a
        LEFT JOIN patients p ON a.patient_id = p.id
        LEFT JOIN doctors d ON a.assigned_doctor_id = d.id
        ORDER BY a.id DESC
    """, fetch_all=True) or []
    follow_ups = execute_query("""
        SELECT * FROM consultations 
        WHERE follow_up_date IS NOT NULL 
          AND follow_up_date != '' 
          AND follow_up_date != 'None'
        ORDER BY id DESC
    """, fetch_all=True) or []
    notifications = execute_query("SELECT * FROM notifications ORDER BY id DESC LIMIT 50", fetch_all=True) or []

    queue = [a for a in appointments if a['status'] in ('Waiting', 'Assigned', 'In Progress')]
    available_docs = [d for d in doctors if d.get('availability') == 'Available']

    stats = {
        "total_patients": len(patients),
        "waiting_triage": sum(1 for a in appointments if not a.get('bp') or a.get('bp') == ''),
        "triaged_today": sum(1 for a in appointments if a.get('bp') and a.get('bp') != ''),
        "waiting_count": len(queue),
        "today_count": len(appointments),
        "available_doctors_count": len(available_docs)
    }

    return render_template(
        'nurse_dashboard.html',
        user_name=session.get('full_name'),
        role=session.get('role'),
        stats=stats,
        queue=queue,
        appointments=appointments,
        all_appointments=appointments,
        follow_ups=follow_ups,
        patients=patients,
        doctors=doctors,
        notifications=notifications
    )
