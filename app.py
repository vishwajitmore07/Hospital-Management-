from flask import Flask, redirect, url_for, session, jsonify
from config import Config
from routes.auth import auth_bp
from routes.patients import patients_bp
from routes.doctors import doctors_bp
from routes.nurses import nurses_bp
from routes.appointments import appointments_bp
from routes.consultations import consultations_bp
from routes.notifications import notifications_bp
from routes.settings import settings_bp
from routes.departments import departments_bp

app = Flask(__name__, static_folder='static', template_folder='templates')
app.config.from_object(Config)

# Register Flask Blueprints
app.register_blueprint(auth_bp)
app.register_blueprint(patients_bp, url_prefix='/api/patients')
app.register_blueprint(doctors_bp, url_prefix='/api/doctors')
app.register_blueprint(nurses_bp, url_prefix='/api/nurses')
app.register_blueprint(appointments_bp, url_prefix='/api/appointments')
app.register_blueprint(consultations_bp, url_prefix='/api/consultations')
app.register_blueprint(notifications_bp, url_prefix='/api/notifications')
app.register_blueprint(settings_bp, url_prefix='/api/settings')
app.register_blueprint(departments_bp, url_prefix='/api/departments')

@app.route('/')
@app.route('/dashboard')
def root_route():
    if 'user_id' in session:
        role = session.get('role')
        if role == 'Admin':
            return redirect(url_for('auth.admin_dashboard'))
        elif role == 'Nurse':
            return redirect(url_for('auth.nurse_dashboard'))
        else:
            return redirect(url_for('auth.doctor_dashboard'))
    return redirect(url_for('auth.login_page'))

@app.route('/favicon.ico')
def favicon():
    return '', 204

@app.route('/api/health')
def health_check():
    return jsonify({"status": "healthy", "architecture": "Flask + MySQL", "branding": "HealthVision"})

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000, debug=True)
