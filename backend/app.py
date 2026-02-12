from flask import Flask, request, send_file, jsonify, session, send_from_directory, redirect
from flask_cors import CORS
import pandas as pd
from datetime import datetime
import io
import os
from werkzeug.security import generate_password_hash, check_password_hash
import functools

# Import the new calculations module
from calculations import PayrollCalculator

app = Flask(__name__)
app.secret_key = 'payroll-system-secret-key-2024'
CORS(app, supports_credentials=True)

# Initialize the payroll calculator
calculator = PayrollCalculator()

ALLOWED_EXTENSIONS = {"xlsx", "xls", "csv"}

# Serve frontend files
@app.route('/frontend/<path:path>')
def serve_frontend(path):
    frontend_path = os.path.join('..', 'frontend')
    return send_from_directory(frontend_path, path)

@app.route('/frontend/')
def serve_frontend_index():
    frontend_path = os.path.join('..', 'frontend')
    return send_from_directory(frontend_path, 'index.html')

# Serve login page
@app.route('/login-page')
def login_page():
    frontend_path = os.path.join('..', 'frontend')
    return send_from_directory(frontend_path, 'login.html')

# Serve login.html at root
@app.route('/')
def home():
    frontend_path = os.path.join('..', 'frontend')
    return send_from_directory(frontend_path, 'login.html')

# User Database (In production, use a real database)
USERS = {
    'admin': {
        'password': generate_password_hash('admin123'),
        'name': 'System Administrator',
        'role': 'admin',
        'email': 'admin@gvk.com'
    },
    'manager': {
        'password': generate_password_hash('manager123'),
        'name': 'Department Manager',
        'role': 'manager',
        'email': 'manager@gvk.com'
    },
    'hr': {
        'password': generate_password_hash('hr123'),
        'name': 'HR Executive',
        'role': 'hr',
        'email': 'hr@gvk.com'
    },
    'demo': {
        'password': generate_password_hash('demo123'),
        'name': 'Demo User',
        'role': 'viewer',
        'email': 'demo@gvk.com'
    }
}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def is_authenticated():
    return 'user_id' in session

def require_login(f):
    @functools.wraps(f)
    def decorated_function(*args, **kwargs):
        if not is_authenticated():
            return jsonify({'error': 'Authentication required'}), 401
        return f(*args, **kwargs)
    return decorated_function

# API Routes
@app.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    
    if username in USERS and check_password_hash(USERS[username]['password'], password):
        session['user_id'] = username
        session['user_name'] = USERS[username]['name']
        session['user_role'] = USERS[username]['role']
        
        return jsonify({
            'success': True,
            'message': 'Login successful',
            'user': {
                'username': username,
                'name': USERS[username]['name'],
                'role': USERS[username]['role'],
                'email': USERS[username]['email']
            }
        })
    else:
        return jsonify({
            'success': False,
            'message': 'Invalid username or password'
        }), 401

@app.route('/logout', methods=['POST'])
def logout():
    # Clear the user session
    session.clear()
    return jsonify({'success': True, 'message': 'Logged out successfully'})

@app.route('/api/current-user')
def get_current_user():
    if is_authenticated():
        return jsonify({
            'username': session['user_id'],
            'name': session['user_name'],
            'role': session['user_role'],
            'authenticated': True
        })
    return jsonify({'authenticated': False})

@app.route('/api/process-payroll', methods=['POST'])
@require_login
def process_payroll():
    """Process payroll using the new calculation module"""
    try:
        if 'attendance' not in request.files or 'rates' not in request.files:
            return jsonify({'success': False, 'error': 'Please upload both files'}), 400
        
        attendance_file = request.files['attendance']
        rates_file = request.files['rates']
        year = int(request.form.get('year', datetime.now().year))
        month = int(request.form.get('month', datetime.now().month))
        
        if not allowed_file(attendance_file.filename):
            return jsonify({'success': False, 'error': 'Attendance file must be Excel or CSV'}), 400
        if not allowed_file(rates_file.filename):
            return jsonify({'success': False, 'error': 'Rates file must be Excel or CSV'}), 400
        
        # Save files temporarily
        uploads_dir = 'uploads'
        os.makedirs(uploads_dir, exist_ok=True)
        
        attendance_path = os.path.join(uploads_dir, f'attendance_{datetime.now().timestamp()}.xlsx')
        rates_path = os.path.join(uploads_dir, f'rates_{datetime.now().timestamp()}.xlsx')
        
        attendance_file.save(attendance_path)
        rates_file.save(rates_path)
        
        # Process payroll using the new calculator
        results = calculator.process_payroll(attendance_path, rates_path, year, month)
        
        # Clean up temporary files
        if os.path.exists(attendance_path):
            os.remove(attendance_path)
        if os.path.exists(rates_path):
            os.remove(rates_path)
        
        if results.get('success'):
            # Store in session for download
            session['last_report'] = results
            session['summary'] = results.get('summary', {})
            
            # Add processing metadata
            results['processed_by'] = session['user_name']
            results['timestamp'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            
            return jsonify(results)
        else:
            return jsonify({
                'success': False,
                'error': results.get('error', 'Unknown error during payroll processing')
            }), 500
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/generate-report', methods=['POST'])
@require_login
def generate_report():
    """Generate and download report in specified format"""
    try:
        data = request.get_json()
        results = data.get('results')
        format_type = data.get('format', 'excel').lower()
        
        if not results:
            return jsonify({'success': False, 'error': 'No results provided'}), 400
        
        # Create temporary file
        import tempfile
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        if format_type == 'excel':
            with tempfile.NamedTemporaryFile(delete=False, suffix='.xlsx') as tmp:
                output_path = calculator.generate_excel_report(results, tmp.name)
                mimetype = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                filename = f'payroll_report_{timestamp}.xlsx'
        elif format_type == 'json':
            with tempfile.NamedTemporaryFile(delete=False, suffix='.json') as tmp:
                output_path = calculator.generate_json_report(results, tmp.name)
                mimetype = 'application/json'
                filename = f'payroll_report_{timestamp}.json'
        else:
            return jsonify({'success': False, 'error': 'Unsupported format. Use "excel" or "json"'}), 400
        
        # Send file and schedule cleanup
        import threading
        import time
        
        def cleanup_file(file_path):
            time.sleep(10)  # Wait 10 seconds before cleanup
            if os.path.exists(file_path):
                os.remove(file_path)
        
        threading.Thread(target=cleanup_file, args=(output_path,)).start()
        
        return send_file(
            output_path,
            mimetype=mimetype,
            as_attachment=True,
            download_name=filename
        )
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/download-report', methods=['GET'])
@require_login
def download_report():
    """Download the last processed report"""
    results = session.get('last_report', {})
    if not results or not results.get('success'):
        return jsonify({'success': False, 'error': 'No report available. Process payroll first.'}), 400
    
    try:
        import tempfile
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        with tempfile.NamedTemporaryFile(delete=False, suffix='.xlsx') as tmp:
            output_path = calculator.generate_excel_report(results, tmp.name)
            
            # Clean up after sending
            import threading
            import time
            
            def cleanup_file(file_path):
                time.sleep(10)
                if os.path.exists(file_path):
                    os.remove(file_path)
            
            threading.Thread(target=cleanup_file, args=(output_path,)).start()
            
            return send_file(
                output_path,
                mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                as_attachment=True,
                download_name=f'payroll_report_{timestamp}.xlsx'
            )
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/test', methods=['GET'])
def test_api():
    """Test endpoint to verify API is working"""
    return jsonify({
        'status': 'ok',
        'message': 'Payroll API is running',
        'calculator': 'PayrollCalculator module loaded successfully',
        'endpoints': {
            'process_payroll': '/api/process-payroll (POST)',
            'generate_report': '/api/generate-report (POST)',
            'download_report': '/api/download-report (GET)',
            'login': '/login (POST)',
            'logout': '/logout (POST)'
        }
    })

@app.route('/api/dashboard/stats', methods=['GET'])
@require_login
def get_dashboard_stats():
    return jsonify({
        'success': True,
        'total_employees': 156,
        'active_employees': 142,
        'monthly_payroll': 1250000,
        'attendance_rate': 94.5,
        'upcoming_payroll': 1350000,
        'avg_salary': 42500,
        'total_departments': 8,
        'processing_date': datetime.now().strftime('%Y-%m-%d')
    })

@app.route('/api/users/change-password', methods=['POST'])
@require_login
def change_user_password():
    try:
        data = request.get_json()
        current_password = data.get('current_password')
        new_password = data.get('new_password')
        
        username = session['user_id']
        
        if username in USERS and check_password_hash(USERS[username]['password'], current_password):
            USERS[username]['password'] = generate_password_hash(new_password)
            return jsonify({'success': True, 'message': 'Password changed successfully'})
        else:
            return jsonify({'success': False, 'message': 'Current password is incorrect'}), 401
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/employees', methods=['GET'])
@require_login
def get_employees():
    # Sample employee data
    employees = [
        {'id': 'EMP001', 'name': 'John Smith', 'department': 'Production', 'position': 'Operator', 'rate': 25, 'status': 'active'},
        {'id': 'EMP002', 'name': 'Sarah Johnson', 'department': 'Administration', 'position': 'Manager', 'rate': 40, 'status': 'active'},
        {'id': 'EMP003', 'name': 'Mike Williams', 'department': 'Management', 'position': 'Supervisor', 'rate': 35, 'status': 'active'},
        {'id': 'EMP004', 'name': 'Emily Brown', 'department': 'Production', 'position': 'Technician', 'rate': 28, 'status': 'inactive'},
        {'id': 'EMP005', 'name': 'David Miller', 'department': 'Support', 'position': 'IT Support', 'rate': 32, 'status': 'active'},
        {'id': 'EMP006', 'name': 'Lisa Anderson', 'department': 'HR', 'position': 'Recruiter', 'rate': 30, 'status': 'active'},
        {'id': 'EMP007', 'name': 'Robert Wilson', 'department': 'Finance', 'position': 'Accountant', 'rate': 38, 'status': 'active'},
        {'id': 'EMP008', 'name': 'Maria Garcia', 'department': 'Production', 'position': 'Quality Control', 'rate': 27, 'status': 'active'},
    ]
    return jsonify({'success': True, 'employees': employees})

@app.route('/api/recent-activities', methods=['GET'])
@require_login
def get_recent_activities():
    activities = [
        {
            'type': 'payroll',
            'message': 'December 2023 payroll processed successfully',
            'time': '2 hours ago',
            'user': 'admin'
        },
        {
            'type': 'employee',
            'message': 'New employee "John Smith" registered',
            'time': '1 day ago',
            'user': 'hr'
        },
        {
            'type': 'system',
            'message': 'System backup completed successfully',
            'time': '2 days ago',
            'user': 'admin'
        },
        {
            'type': 'payroll',
            'message': 'November 2023 reports generated',
            'time': '3 days ago',
            'user': 'manager'
        }
    ]
    return jsonify({'success': True, 'activities': activities})

@app.route('/api/health', methods=['GET'])
def health_check():
    return jsonify({
        'success': True,
        'status': 'healthy',
        'service': 'GVK Payroll System',
        'version': '2.0.0',
        'calculator_version': '1.0.0',
        'timestamp': datetime.now().isoformat()
    })

@app.route('/api/calculator/test', methods=['GET'])
def calculator_test():
    """Test the calculator module directly"""
    try:
        # Create some test data
        test_results = calculator.parse_time_cell("09:00 13:00 14:00 18:00")
        
        return jsonify({
            'success': True,
            'message': 'Calculator module working',
            'test_data': {
                'time_parsing': str(test_results),
                'calculator_class': 'PayrollCalculator',
                'methods': ['process_payroll', 'generate_excel_report', 'parse_time_cell']
            }
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# Error handlers
@app.errorhandler(404)
def not_found(error):
    return jsonify({'success': False, 'error': 'Not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'success': False, 'error': 'Internal server error'}), 500

@app.errorhandler(401)
def unauthorized(error):
    return jsonify({
        'success': False,
        'error': 'Unauthorized access',
        'message': 'Please login to access this resource'
    }), 401

if __name__ == '__main__':
    # Create directories if they don't exist
    if not os.path.exists('uploads'):
        os.makedirs('uploads')
    
    print("=" * 60)
    print("GVK PAYROLL SYSTEM - Backend Server v2.0")
    print("=" * 60)
    print(f"Server URL: http://localhost:5000")
    print(f"Login Page: http://localhost:5000/")
    print(f"Dashboard: http://localhost:5000/frontend/index.html")
    print("=" * 60)
    print("DEFAULT LOGIN CREDENTIALS:")
    print("  • admin      / admin123    (System Administrator)")
    print("  • manager    / manager123  (Department Manager)")
    print("  • hr         / hr123       (HR Executive)")
    print("  • demo       / demo123     (Demo User - Viewer)")
    print("=" * 60)
    print("NEW FEATURES:")
    print("  • Enhanced payroll calculations module")
    print("  • Advanced time parsing (multiple sessions, breaks)")
    print("  • Day-specific rules (Wednesday 7.5h, Sunday 8h + OT)")
    print("  • Support for 'H' (Holiday) entries")
    print("=" * 60)
    print("API ENDPOINTS:")
    print("  • POST /api/process-payroll  - Process payroll with files")
    print("  • POST /api/generate-report  - Generate report in Excel/JSON")
    print("  • GET  /api/download-report  - Download last report")
    print("  • GET  /api/test             - Test API status")
    print("  • GET  /api/calculator/test  - Test calculator module")
    print("=" * 60)
    print("Starting server with enhanced calculation module...")
    
    app.run(debug=True, port=5000, host='0.0.0.0')