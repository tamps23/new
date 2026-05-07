-- Admin Users Table
CREATE TABLE IF NOT EXISTS admins (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Approved Pass Registry
CREATE TABLE IF NOT EXISTS registry (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    plate TEXT NOT NULL,
    phone TEXT,
    messenger TEXT,
    helmet_info TEXT,
    vehicle_type TEXT NOT NULL, -- 'Cars', 'Motorcycle', 'Private', 'Deliveries'
    photo_blob TEXT, -- Base64 encoded or path
    helmet_photo_blob TEXT,
    reg_time DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Pending Registration Requests
CREATE TABLE IF NOT EXISTS pending_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    plate TEXT NOT NULL,
    phone TEXT,
    messenger TEXT,
    helmet_info TEXT,
    vehicle_type TEXT,
    photo_blob TEXT,
    helmet_photo_blob TEXT,
    status TEXT DEFAULT 'Pending', -- 'Pending', 'Approved', 'Rejected'
    submitted_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Vehicle Entry/Exit Logs
CREATE TABLE IF NOT EXISTS vehicle_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    registry_id INTEGER,
    name TEXT,
    plate TEXT NOT NULL,
    vehicle_type TEXT,
    spot TEXT,
    notes TEXT,
    log_in_time DATETIME DEFAULT CURRENT_TIMESTAMP,
    log_out_time DATETIME,
    FOREIGN KEY (registry_id) REFERENCES registry(id)
);

-- Capacity Settings
CREATE TABLE IF NOT EXISTS settings (
    category TEXT PRIMARY KEY,
    vehicle_limit INTEGER DEFAULT 10,
    helmet_limit INTEGER DEFAULT 10
);

INSERT OR IGNORE INTO settings (category, vehicle_limit, helmet_limit) VALUES 
('Cars', 999999, 999999),
('Motorcycle', 999999, 999999),
('Private', 999999, 999999),
('Deliveries', 999999, 999999);