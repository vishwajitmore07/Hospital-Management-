import unittest
from flask import session
from werkzeug.security import generate_password_hash
import app as flask_app
from config import Config
from database import execute_query

class TestAuthenticationForensicStrict(unittest.TestCase):
    def setUp(self):
        flask_app.app.config['TESTING'] = True
        flask_app.app.config['SECRET_KEY'] = 'test-secret-key-12345'
        self.client = flask_app.app.test_client()

        # Clean up users table for clean test state
        execute_query("DELETE FROM users", commit=True)

    def tearDown(self):
        execute_query("DELETE FROM users", commit=True)

    def test_01_health_check(self):
        response = self.client.get('/api/health')
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data['status'], 'healthy')
        self.assertEqual(data['architecture'], 'Flask + MySQL')

    def test_02_unauthenticated_access_guards(self):
        # HTML routes redirect to /login
        for route in ['/dashboard/admin', '/admin', '/dashboard/doctor', '/doctor', '/dashboard/nurse', '/nurse']:
            res = self.client.get(route)
            self.assertEqual(res.status_code, 302)
            self.assertIn('/login', res.headers['Location'])

        # API routes return 401 Unauthorized
        res = self.client.get('/api/auth/session')
        self.assertEqual(res.status_code, 200)
        self.assertFalse(res.get_json()['authenticated'])

    def test_03_invalid_login_credentials(self):
        # Nonexistent email
        res = self.client.post('/api/auth/login', json={'email': 'nonexistent@hospital.com', 'password': 'pass'}, follow_redirects=False)
        self.assertEqual(res.status_code, 401)
        self.assertIn('Invalid Email or Password', res.get_json()['error'])

        # Create active doctor
        pw_hash = generate_password_hash("correctpass123")
        execute_query(
            "INSERT INTO users (email, password_hash, role, full_name) VALUES (%s, %s, %s, %s)",
            ("doctor@hospital.com", pw_hash, "Doctor", "Dr. Smith"),
            commit=True
        )

        # Existing email with wrong password
        res = self.client.post('/api/auth/login', json={'email': 'doctor@hospital.com', 'password': 'wrongpassword'}, follow_redirects=False)
        self.assertEqual(res.status_code, 401)

    def test_04_environment_bootstrap_admin_login(self):
        # Initial login using Config.INITIAL_ADMIN_EMAIL & Config.INITIAL_ADMIN_PASSWORD
        env_email = Config.INITIAL_ADMIN_EMAIL
        env_pass = Config.INITIAL_ADMIN_PASSWORD

        res = self.client.post('/api/auth/login', json={'email': env_email, 'password': env_pass})
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data['user']['role'], 'Admin')

        with self.client.session_transaction() as sess:
            self.assertEqual(sess['role'], 'Admin')

    def test_05_role_based_access_control_both_html_and_api(self):
        # Seed 3 users: Admin, Doctor, Nurse
        execute_query("INSERT INTO users (email, password_hash, role, full_name) VALUES (%s, %s, %s, %s)", ("admin@test.com", generate_password_hash("pass"), "Admin", "Admin User"), commit=True)
        execute_query("INSERT INTO users (email, password_hash, role, full_name) VALUES (%s, %s, %s, %s)", ("doctor@test.com", generate_password_hash("pass"), "Doctor", "Doctor User"), commit=True)
        execute_query("INSERT INTO users (email, password_hash, role, full_name) VALUES (%s, %s, %s, %s)", ("nurse@test.com", generate_password_hash("pass"), "Nurse", "Nurse User"), commit=True)

        # 1. Admin Session Tests
        self.client.post('/login', data={'email': 'admin@test.com', 'password': 'pass'})
        res = self.client.get('/dashboard/admin')
        self.assertEqual(res.status_code, 200)
        
        # Admin trying to access Doctor dashboard is redirected to own Admin dashboard
        res = self.client.get('/dashboard/doctor')
        self.assertEqual(res.status_code, 302)
        self.assertTrue('/dashboard/admin' in res.headers['Location'] or '/admin' in res.headers['Location'])

        # 2. Doctor Session Tests
        self.client.get('/logout')
        self.client.post('/login', data={'email': 'doctor@test.com', 'password': 'pass'})
        res = self.client.get('/dashboard/doctor')
        self.assertEqual(res.status_code, 200)
        
        # Doctor trying to access Admin dashboard is redirected to own Doctor dashboard
        res = self.client.get('/dashboard/admin')
        self.assertEqual(res.status_code, 302)
        self.assertTrue('/dashboard/doctor' in res.headers['Location'] or '/doctor' in res.headers['Location'])

        # 3. Nurse Session Tests
        self.client.get('/logout')
        self.client.post('/login', data={'email': 'nurse@test.com', 'password': 'pass'})
        res = self.client.get('/dashboard/nurse')
        self.assertEqual(res.status_code, 200)
        
        # Nurse trying to access Admin dashboard is redirected to own Nurse dashboard
        res = self.client.get('/dashboard/admin')
        self.assertEqual(res.status_code, 302)
        self.assertTrue('/dashboard/nurse' in res.headers['Location'] or '/nurse' in res.headers['Location'])

    def test_06_deleted_user_cannot_login(self):
        execute_query(
            "INSERT INTO users (email, password_hash, role, full_name, is_deleted) VALUES (%s, %s, %s, %s, 1)",
            ("deleted@hospital.com", generate_password_hash("pass"), "Doctor", "Deleted Doctor"),
            commit=True
        )

        res = self.client.post('/api/auth/login', json={'email': 'deleted@hospital.com', 'password': 'pass'})
        self.assertEqual(res.status_code, 401)

    def test_07_password_setup_security_guards(self):
        # Staff user with initial unusable hash can set password
        execute_query(
            "INSERT INTO users (email, password_hash, role, full_name) VALUES (%s, %s, %s, %s)",
            ("newstaff@hospital.com", "unusable_placeholder", "Doctor", "New Staff"),
            commit=True
        )

        res = self.client.post('/api/auth/setup-password', json={'email': 'newstaff@hospital.com', 'new_password': 'newsecretpassword123'})
        self.assertEqual(res.status_code, 200)

        # Unauthenticated password reset attempt on active staff account is rejected (403 Forbidden)
        res = self.client.post('/api/auth/setup-password', json={'email': 'newstaff@hospital.com', 'new_password': 'hackedpassword'})
        self.assertEqual(res.status_code, 403)
        self.assertIn('Unauthorized password setup request', res.get_json()['error'])

        # Reset with active Admin session is allowed
        execute_query("INSERT INTO users (email, password_hash, role, full_name) VALUES (%s, %s, %s, %s)", ("admin_test@hospital.com", generate_password_hash("adminpass"), "Admin", "Admin User"), commit=True)
        self.client.post('/login', data={'email': 'admin_test@hospital.com', 'password': 'adminpass'})
        res = self.client.post('/api/auth/setup-password', json={'email': 'newstaff@hospital.com', 'new_password': 'adminresetpassword123'})
        self.assertEqual(res.status_code, 200)

    def test_08_logout_clears_session(self):
        execute_query("INSERT INTO users (email, password_hash, role, full_name) VALUES (%s, %s, %s, %s)", ("user@test.com", generate_password_hash("pass"), "Doctor", "Doctor User"), commit=True)
        self.client.post('/login', data={'email': 'user@test.com', 'password': 'pass'})

        res = self.client.get('/logout', follow_redirects=True)
        self.assertEqual(res.status_code, 200)

        res = self.client.get('/api/auth/session')
        self.assertFalse(res.get_json()['authenticated'])

if __name__ == '__main__':
    unittest.main()
