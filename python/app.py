import sqlite3
import os
from flask import Flask, render_template, send_from_directory, jsonify, request, g

# Setting template_folder to '.' allows Flask to find index.html in the same directory
app = Flask(__name__, template_folder='.')
DATABASE = 'vsecurity.db'

def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
    return db

@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

def init_db():
    with app.app_context():
        db = get_db()
        # Load schema from the file created above
        schema_path = os.path.join(os.path.dirname(__file__), 'schema.sql')
        if os.path.exists(schema_path):
            with open(schema_path, 'r') as f:
                db.cursor().executescript(f.read())
            db.commit()

@app.route('/')
def index():
    # Serves the Single Page Application
    return render_template('index.html')

@app.route('/portal')
def portal():
    # Serves the User Registration and Self-Access Portal
    return render_template('portal.html')

# --- API Endpoints ---

@app.route('/api/v1/status', methods=['GET'])
def api_status():
    """Check the health and status of the backend system."""
    return jsonify({"status": "online", "version": "1.0.0"}), 200

# --- Admin Dashboard Endpoints ---

@app.route('/api/v1/registry', methods=['GET'])
def get_registry():
    db = get_db()
    cursor = db.cursor()
    cursor.execute('SELECT * FROM registry ORDER BY reg_time DESC')
    rows = [dict(row) for row in cursor.fetchall()]
    return jsonify(rows)

@app.route('/api/v1/registry', methods=['POST'])
def add_to_registry():
    data = request.get_json()
    db = get_db()
    db.execute('''
        INSERT INTO registry (name, plate, phone, messenger, helmet_info, vehicle_type, photo_blob, helmet_photo_blob)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', (data['name'], data['plate'].upper(), data.get('phone'), data.get('messenger'), 
          data.get('helmet'), data['type'], data.get('photo'), data.get('helmetPhoto')))
    db.commit()
    return jsonify({"message": "Pass issued successfully"}), 201

@app.route('/api/v1/pending', methods=['GET'])
def get_pending():
    db = get_db()
    cursor = db.cursor()
    cursor.execute("SELECT * FROM pending_requests WHERE status = 'Pending' ORDER BY submitted_at DESC")
    return jsonify([dict(row) for row in cursor.fetchall()])

@app.route('/api/v1/approve/<int:req_id>', methods=['POST'])
def approve_request(req_id):
    db = get_db()
    cursor = db.cursor()
    # Get the data from pending
    cursor.execute('SELECT * FROM pending_requests WHERE id = ?', (req_id,))
    req = cursor.fetchone()
    if not req:
        return jsonify({"error": "Request not found"}), 404

    # Insert into registry
    cursor.execute('''
        INSERT INTO registry (name, plate, phone, messenger, helmet_info, vehicle_type, photo_blob, helmet_photo_blob)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        req['name'], 
        req['plate'], 
        req['phone'], 
        req['messenger'], 
        req['helmet_info'], 
        req['vehicle_type'], 
        req['photo_blob'], 
        req['helmet_photo_blob']
    ))
    # Delete from pending
    cursor.execute('DELETE FROM pending_requests WHERE id = ?', (req_id,))
    db.commit()
    return jsonify({
        "message": f"Approved {req['name']} and added to registry",
        "status": "Registered"
    }), 200

@app.route('/api/v1/reject/<int:req_id>', methods=['DELETE'])
def reject_request(req_id):
    db = get_db()
    db.execute('DELETE FROM pending_requests WHERE id = ?', (req_id,))
    db.commit()
    return jsonify({"message": "Request rejected"})

@app.route('/api/v1/logs', methods=['GET'])
def get_logs():
    db = get_db()
    cursor = db.cursor()
    # Include photo from registry for visual recognition
    cursor.execute('''
        SELECT l.*, r.photo_blob 
        FROM vehicle_logs l
        LEFT JOIN registry r ON l.registry_id = r.id
        ORDER BY l.log_in_time DESC
    ''')
    return jsonify([dict(row) for row in cursor.fetchall()])

@app.route('/api/v1/logs/entry', methods=['POST'])
def log_entry():
    data = request.get_json()
    db = get_db()
    cursor = db.cursor()
    
    plate = data.get('plate', '').strip().upper()
    name = data.get('name')
    v_type = data.get('type') or data.get('vehicle_type')
    reg_id = None

    # Always attempt recognition: Check if plate exists in registry
    cursor.execute('SELECT id, name, vehicle_type FROM registry WHERE plate = ? ORDER BY reg_time DESC LIMIT 1', (plate,))
    reg = cursor.fetchone()
    if reg:
        reg_id = reg['id']
        name = reg['name']
        v_type = reg['vehicle_type']

    db.execute('''
        INSERT INTO vehicle_logs (registry_id, name, plate, vehicle_type, spot, notes)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (reg_id, name or 'Visitor', plate, v_type or 'Private', data.get('spot'), data.get('notes', '')))
    
    db.commit()
    return jsonify({"message": "Entry logged"}), 201

@app.route('/api/v1/logs/exit', methods=['PUT'])
def log_exit():
    data = request.get_json() # expects plate
    plate = data.get('plate', '').upper()
    db = get_db()
    cursor = db.execute('''
        UPDATE vehicle_logs 
        SET log_out_time = CURRENT_TIMESTAMP 
        WHERE id = (
            SELECT id FROM vehicle_logs 
            WHERE plate = ? AND log_out_time IS NULL 
            ORDER BY log_in_time DESC LIMIT 1
        )
    ''', (plate,))
    db.commit()
    
    if cursor.rowcount == 0:
        return jsonify({"error": "No active entry found for this plate"}), 404
    return jsonify({"message": "Exit logged"})

@app.route('/api/v1/settings', methods=['GET', 'POST'])
def manage_settings():
    db = get_db()
    if request.method == 'POST':
        data = request.get_json()
        db.execute('''
            UPDATE settings 
            SET vehicle_limit = ?, helmet_limit = ? 
            WHERE category = ?
        ''', (data['vehicle_limit'], data['helmet_limit'], data['category']))
        db.commit()
        return jsonify({"message": "Settings updated"})
    
    cursor = db.cursor()
    cursor.execute('SELECT * FROM settings')
    return jsonify([dict(row) for row in cursor.fetchall()])

@app.route('/api/v1/registry/<int:reg_id>', methods=['DELETE'])
def delete_registry(reg_id):
    db = get_db()
    db.execute('DELETE FROM registry WHERE id = ?', (reg_id,))
    db.commit()
    return jsonify({"message": "Access revoked"})

@app.route('/api/v1/reset-logs', methods=['POST'])
def reset_logs():
    db = get_db()
    db.execute('DELETE FROM vehicle_logs')
    db.commit()
    return jsonify({"message": "Logs cleared"})

# --- Portal Specific APIs ---

@app.route('/api/v1/portal/config', methods=['GET'])
def api_portal_config():
    """Provides the portal with necessary configuration and system status."""
    db = get_db()
    cursor = db.cursor()
    cursor.execute('SELECT category, vehicle_limit, helmet_limit FROM settings')
    settings = [dict(row) for row in cursor.fetchall()]
    return jsonify({
        "status": "online",
        "settings": settings,
        "server_time": db.execute('SELECT CURRENT_TIMESTAMP').fetchone()[0]
    })

@app.route('/api/v1/portal/check/<plate>', methods=['GET'])
def api_portal_check(plate):
    """Checks the status and history of a specific plate for the user portal."""
    plate = plate.strip().upper()
    db = get_db()
    cursor = db.cursor()
    
    # 1. Check if already in official registry
    cursor.execute('SELECT name, vehicle_type, reg_time FROM registry WHERE plate = ?', (plate,))
    reg = cursor.fetchone()
    if reg:
        # Include recent logs for "Self-Access" functionality
        cursor.execute('SELECT log_in_time, log_out_time, spot FROM vehicle_logs WHERE plate = ? ORDER BY log_in_time DESC LIMIT 5', (plate,))
        logs = [dict(row) for row in cursor.fetchall()]
        
        # Format logs for frontend (handle null/empty)
        formatted_logs = []
        for log in logs:
            l = dict(log)
            if not l.get('log_out_time'): l['log_out_time'] = "---"
            formatted_logs.append(l)

        return jsonify({
            "status": "Registered", 
            "plate": plate,
            "data": dict(reg),
            "recent_logs": formatted_logs
        }), 200
    
    # 2. Check if there is a pending request
    cursor.execute('SELECT status, submitted_at FROM pending_requests WHERE plate = ? ORDER BY submitted_at DESC LIMIT 1', (plate,))
    pending = cursor.fetchone()
    if pending:
        return jsonify({"status": pending['status'], "data": dict(pending)}), 200
        
    return jsonify({"status": "Not Found", "message": "No registration or request found."}), 404

@app.route('/api/v1/portal/submit', methods=['POST'])
def api_portal_submit():
    """Handles data submission from the registration portal."""
    try:
        data = request.get_json()
        plate = data.get('plate', '').strip().upper()
        if not plate:
            return jsonify({"error": "Plate number is required"}), 400

        db = get_db()
        cursor = db.cursor()

        # Insert the request
        cursor.execute('''
            INSERT INTO pending_requests (name, plate, phone, messenger, helmet_info, vehicle_type, photo_blob, helmet_photo_blob, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            data.get('name'),
            plate,
            data.get('phone'),
            data.get('messenger'),
            data.get('helmet'),
            data.get('type') or data.get('vehicle_type'),
            data.get('photo'),
            data.get('helmetPhoto'),
            'Pending'
        ))
        db.commit()
        return jsonify({"message": "Registration request submitted", "id": cursor.lastrowid}), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route('/manifest.json')
def manifest():
    return send_from_directory('.', 'manifest.json')

@app.route('/sw.js')
def service_worker():
    # A slightly more descriptive placeholder that aids in PWA installation
    sw_code = """
    self.addEventListener('install', (e) => { self.skipWaiting(); });
    self.addEventListener('activate', (e) => { e.waitUntil(clients.claim()); });
    self.addEventListener('fetch', (e) => { });
    """
    return sw_code, 200, {'Content-Type': 'application/javascript'}

if __name__ == '__main__':
    init_db()
    # Set to debug=True for development
    app.run(host='0.0.0.0', port=5000, debug=True)
