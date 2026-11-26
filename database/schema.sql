-- Database Schema for Patient Management System (Mini-Project)
-- Target Database: patient_management_db

-- 1. Users Table
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('Admin', 'Doctor', 'Nurse') NOT NULL DEFAULT 'Doctor',
    full_name VARCHAR(150) NOT NULL,
    firebase_uid VARCHAR(128) NULL,
    is_deleted TINYINT(1) DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 2. Departments Table
CREATE TABLE IF NOT EXISTS departments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE,
    room_number VARCHAR(50) NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 3. Doctor Profiles Table
CREATE TABLE IF NOT EXISTS doctors (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL UNIQUE,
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
    deleted_at DATETIME NULL,
    deleted_by VARCHAR(255) NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (department_id) REFERENCES departments(id) ON DELETE SET NULL
);

-- 4. Nurse Profiles Table
CREATE TABLE IF NOT EXISTS nurses (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL UNIQUE,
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
    deleted_at DATETIME NULL,
    deleted_by VARCHAR(255) NULL,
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

-- 6. Appointments Table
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
    firestore_id VARCHAR(128) NULL,
    triaged_at DATETIME NULL,
    assigned_at DATETIME NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE CASCADE,
    FOREIGN KEY (assigned_doctor_id) REFERENCES doctors(id) ON DELETE SET NULL
);

-- 7. Consultations Table
CREATE TABLE IF NOT EXISTS consultations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    appointment_id INT NOT NULL,
    patient_id INT NOT NULL,
    doctor_id INT NOT NULL,
    patient_name VARCHAR(150) NOT NULL,
    doctor_name VARCHAR(150) NOT NULL,
    age INT DEFAULT 0,
    gender VARCHAR(20) NULL,
    phone VARCHAR(20) NULL,
    complaint TEXT NULL,
    diagnosis TEXT NOT NULL,
    clinical_notes TEXT NULL,
    treatment_plan TEXT NULL,
    medications TEXT NOT NULL,
    recommended_tests TEXT NULL,
    follow_up_date VARCHAR(20) NULL,
    follow_up_remark TEXT NULL,
    remark_author VARCHAR(150) NULL,
    remark_updated_at DATETIME NULL,
    firestore_id VARCHAR(128) NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (appointment_id) REFERENCES appointments(id) ON DELETE CASCADE,
    FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE CASCADE,
    FOREIGN KEY (doctor_id) REFERENCES doctors(id) ON DELETE CASCADE
);

-- 8. Notifications Table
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

-- 9. Global Settings Table
CREATE TABLE IF NOT EXISTS global_settings (
    setting_key VARCHAR(50) PRIMARY KEY,
    setting_value TEXT NOT NULL,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- 10. Sequence Counters Table
CREATE TABLE IF NOT EXISTS sequence_counters (
    counter_key VARCHAR(50) PRIMARY KEY,
    current_value INT DEFAULT 0,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);
