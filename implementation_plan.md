# Patient Management System — Simple Flask + MySQL Mini Project Proposal

> [!CAUTION]
> **ABSOLUTE FOLDER ISOLATION GUARANTEE:** The original reference project `C:\Users\hp\patient-management\` is READ-ONLY and has NOT been modified, edited, renamed, deleted, or touched in any way. All changes target strictly `C:\Users\hp\patient-management-django\`.

---

## 1. Project Architecture Shift: Django $\rightarrow$ Flask + MySQL

The application is being restructured from a complex multi-layer Django/DRF architecture to a **Simple, Clean Flask + MySQL Mini Project Architecture**.

```mermaid
graph TD
    A[Browser Client: HTML5 / Vanilla JS / Bootstrap 5] --> B[Flask Server: app.py]
    B --> C[Flask Session & Simple Role Checks]
    C --> D[Flask Blueprint Routes]
    D --> E[PyMySQL Database Helper Module: database.py]
    E --> F[MySQL Database: patient_management_db]
    B --> G[Static File Serving & HTML Templates]
```

* **Frontend:** HTML5 Templates, Vanilla CSS3 (Custom Brand Tokens `#2e4a1e`, `#0f172a`), Bootstrap 5, Vanilla JavaScript (`fetch()` API).
* **Backend:** Python 3.9+, Flask, `pymysql` database driver, `werkzeug.security` for password hashing, `python-dotenv`.
* **Database:** MySQL (`patient_management_db`) with a clean 10-table schema.
* **Authentication:** Simple Flask Session Authentication (`flask.session`) with straightforward role checks (`Admin`, `Doctor`, `Nurse`).

---

## 2. Proposed Project Structure (`patient-management-django/`)

```text
patient-management-django/
│
├── app.py                          # Main Flask Application Entry Point
├── config.py                       # Configuration & .env loader
├── database.py                     # PyMySQL Helper (Connection Pool & Query Helper)
├── requirements.txt                # Flask, PyMySQL, python-dotenv, Werkzeug
├── .env                            # Local MySQL credentials (user configured)
├── .env.example                    # Reference environment template
│
├── routes/                         # Flask Blueprints
│   ├── auth.py                     # Login, Logout, Session check, Password Setup
│   ├── admin.py                    # Doctor/Nurse Roster, Departments, Settings
│   ├── doctor.py                   # Consultation pipeline, Case paper, Prescriptions
│   ├── nurse.py                    # Triage, Doctor Assignment, Vitals recording
│   ├── patient.py                  # Walk-in Patient Self-Registration & Patient Records
│   └── notifications.py            # Alert notifications endpoint
│
├── templates/                      # Clean HTML Pages
│   ├── login.html                  # Application Login & Root Route (/)
│   ├── setup_password.html         # Simple Staff Password Setup Page
│   ├── admin_dashboard.html        # Admin Overview & Catalog Management
│   ├── doctor_dashboard.html       # Doctor Clinical Workspace & Consultation Modal
│   ├── nurse_dashboard.html        # Nurse Station Queue & Triage Modal
│   └── patient_register.html       # Public Walk-in Patient Registration Form
│
├── static/                         # Static Assets
│   ├── css/
│   │   ├── bootstrap.min.css       # Bootstrap 5.3
│   │   └── custom-theme.css        # Brand CSS Tokens (#2e4a1e, #0f172a, glassmorphism)
│   ├── js/
│   │   ├── main.js                 # Shared JS Fetch Wrapper & Alert Toasts
│   │   ├── admin.js                # Admin Portal JS Logic
│   │   ├── doctor.js               # Doctor Workspace & Consultation Logic
│   │   ├── nurse.js                # Nurse Station Queue & Vitals Logic
│   │   └── case_paper_preview.js   # HTML2Canvas + jsPDF Printable Case Paper
│   └── images/
│       ├── hospital_logo_1.png     # Copied Brand Asset
│       └── case_paper.jpeg         # Copied Base Stationery Asset
│
└── database/
    └── schema.sql                  # Clean MySQL CREATE TABLE Script
```

---

## 3. Simplified MySQL Database Design (10 Tables)

The proposed schema replaces the complex 14-table Django architecture with a straightforward, normalized 10-table design tailored specifically to the mini project requirements:

```sql
-- database/schema.sql (Proposed Schema - NOT EXECUTED YET)

-- 1. Users Table
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(150) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(150) NOT NULL,
    role ENUM('Admin', 'Doctor', 'Nurse') NOT NULL,
    firebase_uid VARCHAR(128) NULL,
    is_deleted TINYINT(1) DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 2. Departments Table
CREATE TABLE IF NOT EXISTS departments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE,
    room_number VARCHAR(50) NOT NULL,
    firestore_id VARCHAR(128) NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 3. Doctors Table
CREATE TABLE IF NOT EXISTS doctors (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    full_name VARCHAR(150) NOT NULL,
    email VARCHAR(255) NOT NULL,
    phone VARCHAR(20) NOT NULL,
    department_id INT NULL,
    specialization VARCHAR(150) NOT NULL,
    qualification VARCHAR(150) NOT NULL,
    experience VARCHAR(50) NOT NULL,
    room_number VARCHAR(50) DEFAULT '',
    working_shift VARCHAR(50) DEFAULT 'Morning',
    weekly_off VARCHAR(50) DEFAULT 'Sunday',
    consultation_timings VARCHAR(100) DEFAULT '',
    availability ENUM('Available', 'Busy', 'On Break', 'Off Duty') DEFAULT 'Available',
    languages VARCHAR(255) DEFAULT '',
    biography TEXT NULL,
    firebase_uid VARCHAR(128) NULL,
    is_deleted TINYINT(1) DEFAULT 0,
    last_check_in DATETIME NULL,
    last_check_out DATETIME NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (department_id) REFERENCES departments(id) ON DELETE SET NULL
);

-- 4. Nurses Table
CREATE TABLE IF NOT EXISTS nurses (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    full_name VARCHAR(150) NOT NULL,
    email VARCHAR(255) NOT NULL,
    phone VARCHAR(20) NOT NULL,
    department_id INT NULL,
    shift VARCHAR(50) DEFAULT 'Morning',
    availability ENUM('On Duty', 'Off Duty', 'On Break') DEFAULT 'On Duty',
    firebase_uid VARCHAR(128) NULL,
    is_deleted TINYINT(1) DEFAULT 0,
    last_check_in DATETIME NULL,
    last_check_out DATETIME NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (department_id) REFERENCES departments(id) ON DELETE SET NULL
);

-- 5. Master Patients Table
CREATE TABLE IF NOT EXISTS patients (
    id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(150) NOT NULL,
    email VARCHAR(255) NULL,
    phone VARCHAR(20) NOT NULL,
    age INT NULL,
    gender VARCHAR(20) NULL,
    date_of_birth VARCHAR(20) NULL,
    marital_status VARCHAR(50) NULL,
    education VARCHAR(100) NULL,
    occupation VARCHAR(100) NULL,
    parents_occupation VARCHAR(100) NULL,
    blood_group VARCHAR(10) NULL,
    allergies TEXT NULL,
    current_medication TEXT NULL,
    medical_history TEXT NULL,
    address TEXT NULL,
    reason_for_visit TEXT NULL,
    symptoms TEXT NULL,
    history_present_illness TEXT NULL,
    past_history TEXT NULL,
    menstrual_history TEXT NULL,
    emergency_contact_name VARCHAR(150) NULL,
    emergency_contact_phone VARCHAR(20) NULL,
    emergency_contact_relation VARCHAR(50) NULL,
    weight VARCHAR(20) NULL,
    height VARCHAR(20) NULL,
    firestore_id VARCHAR(128) NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 6. Appointments Table (Includes embedded vitals directly)
CREATE TABLE IF NOT EXISTS appointments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    token VARCHAR(20) NOT NULL,
    patient_id INT NOT NULL,
    patient_name VARCHAR(150) NOT NULL,
    age INT DEFAULT 0,
    gender VARCHAR(20) DEFAULT 'Unknown',
    phone VARCHAR(20) NULL,
    complaint TEXT NOT NULL,
    reason_for_visit TEXT NULL,
    status ENUM('Waiting', 'Assigned', 'In Progress', 'Completed') DEFAULT 'Waiting',
    assigned_doctor_id INT NULL,
    assigned_doctor_name VARCHAR(150) NULL,
    type VARCHAR(50) DEFAULT 'Consultation',
    appointment_time VARCHAR(20) NULL,
    follow_up_date VARCHAR(20) NULL,
    diagnosis TEXT NULL,
    medications TEXT NULL,
    bp VARCHAR(20) NULL,
    heart_rate VARCHAR(20) NULL,
    temperature VARCHAR(20) NULL,
    spo2 VARCHAR(20) NULL,
    respiratory_rate VARCHAR(20) NULL,
    triaged_at DATETIME NULL,
    assigned_at DATETIME NULL,
    firestore_id VARCHAR(128) NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE CASCADE,
    FOREIGN KEY (assigned_doctor_id) REFERENCES doctors(id) ON DELETE SET NULL
);

-- 7. Case Papers Table
CREATE TABLE IF NOT EXISTS case_papers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    appointment_id INT NOT NULL,
    patient_id INT NOT NULL,
    doctor_id INT NOT NULL,
    patient_name VARCHAR(150) NOT NULL,
    doctor_name VARCHAR(150) NOT NULL,
    age INT DEFAULT 0,
    complaint TEXT NULL,
    diagnosis TEXT NOT NULL,
    clinical_notes TEXT NULL,
    treatment_plan TEXT NULL,
    medications TEXT NOT NULL,
    recommended_tests TEXT NULL,
    follow_up_date VARCHAR(20) NULL,
    firestore_id VARCHAR(128) NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (appointment_id) REFERENCES appointments(id) ON DELETE CASCADE,
    FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE CASCADE,
    FOREIGN KEY (doctor_id) REFERENCES doctors(id) ON DELETE CASCADE
);

-- 8. Completed Reports Table
CREATE TABLE IF NOT EXISTS completed_reports (
    id INT AUTO_INCREMENT PRIMARY KEY,
    appointment_id INT NOT NULL,
    patient_id INT NOT NULL,
    doctor_id INT NOT NULL,
    patient_name VARCHAR(150) NOT NULL,
    doctor_name VARCHAR(150) NOT NULL,
    age INT DEFAULT 0,
    gender VARCHAR(20) NULL,
    phone VARCHAR(20) NULL,
    diagnosis TEXT NOT NULL,
    clinical_notes TEXT NULL,
    treatment_plan TEXT NULL,
    medications TEXT NOT NULL,
    lab_tests TEXT NULL,
    follow_up_date VARCHAR(20) NULL,
    follow_up_remark TEXT NULL,
    remark_author VARCHAR(150) NULL,
    remark_updated_at DATETIME NULL,
    firestore_id VARCHAR(128) NULL,
    completed_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (appointment_id) REFERENCES appointments(id) ON DELETE CASCADE,
    FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE CASCADE,
    FOREIGN KEY (doctor_id) REFERENCES doctors(id) ON DELETE CASCADE
);

-- 9. Notifications Table
CREATE TABLE IF NOT EXISTS notifications (
    id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    message TEXT NULL,
    type ENUM('emergency', 'checkIn', 'appointment', 'system') DEFAULT 'system',
    patient_name VARCHAR(150) NULL,
    doctor_name VARCHAR(150) NULL,
    follow_up_date VARCHAR(20) NULL,
    is_read TINYINT(1) DEFAULT 0,
    firestore_id VARCHAR(128) NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 10. Global Settings & Token Counter Table
CREATE TABLE IF NOT EXISTS global_settings (
    setting_key VARCHAR(50) PRIMARY KEY,
    setting_value TEXT NOT NULL,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);
```

---

## 4. Preserved Application Functionality

1. **Authentication & Roles:** Login, Logout, Session persistence, and role guards (`Admin`, `Doctor`, `Nurse`).
2. **Walk-in Patient Self-Registration:** Intake form (`/patient/register`) generating token (`T-101`) and placing patient into the Waiting Queue.
3. **Nurse Station & Triage:** Recording vitals (`bp`, `heart_rate`, `temp`, `spo2`, `resp_rate`), assigning doctors, doctor availability tracker.
4. **Doctor Workspace:** Consultation pipeline (`Assigned` $\rightarrow$ `In Progress`), 3-tab modal (History, Examination, Prescription), atomic finalization of visit.
5. **Printable Case Paper:** Pixel-perfect A4 canvas (`CasePaperPreviewModal.js`) rendering clinical text over `case_paper.jpeg` base stationery via `html2canvas` + `jsPDF`.
6. **Follow-Up Registry & Notifications:** Nurse call action remarks, follow-up tracking, and header notification badge alerts.

---

## 5. Django-Related Files to be Removed / Replaced in New Workspace

The following disposable Django-specific files inside `C:\Users\hp\patient-management-django\` will be removed/replaced:

* `backend/manage.py`
* `backend/config/` (`settings.py`, `urls.py`, `wsgi.py`, `asgi.py`)
* `backend/accounts/`
* `backend/departments/`
* `backend/patients/`
* `backend/appointments/`
* `backend/consultations/`
* `backend/notifications/`
* `backend/system_settings/`

---

## 6. Pre-Implementation Status Verification

- [x] Reference project `C:\Users\hp\patient-management\` remains **100% UNTOUCHED and READ-ONLY**.
- [x] NO MySQL databases or tables have been created or modified.
- [x] NO database connections or password guessing executed.
- [x] Implementation paused awaiting your explicit approval.
