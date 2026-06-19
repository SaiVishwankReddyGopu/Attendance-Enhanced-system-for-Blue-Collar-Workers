# database.py - MySQL Database Connection and Setup

import mysql.connector
from mysql.connector import Error
from config import Config

def get_connection():
    """Create and return a MySQL database connection."""
    try:
        connection = mysql.connector.connect(
            host=Config.DB_HOST,
            user=Config.DB_USER,
            password=Config.DB_PASSWORD,
            database=Config.DB_NAME
        )
        if connection.is_connected():
            return connection
    except Error as e:
        print(f"[DB ERROR] Failed to connect to MySQL: {e}")
        return None

def initialize_database():
    """Create database and tables if they don't exist."""
    try:
        # First connect without specifying a DB to create it
        conn = mysql.connector.connect(
            host=Config.DB_HOST,
            user=Config.DB_USER,
            password=Config.DB_PASSWORD
        )
        cursor = conn.cursor()

        # Create database
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {Config.DB_NAME}")
        cursor.execute(f"USE {Config.DB_NAME}")

        # Create users table (for authentication)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                username VARCHAR(100) UNIQUE NOT NULL,
                password VARCHAR(255) NOT NULL,
                role ENUM('worker', 'admin') NOT NULL DEFAULT 'worker',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Create workers table (worker profiles)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS workers (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(150) NOT NULL,
                phone VARCHAR(20),
                contractor VARCHAR(150),
                shift ENUM('morning', 'afternoon', 'night') DEFAULT 'morning',
                username VARCHAR(100) UNIQUE NOT NULL,
                password VARCHAR(255) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (username) REFERENCES users(username) ON DELETE CASCADE
            )
        """)

        # Create attendance table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS attendance (
                id INT AUTO_INCREMENT PRIMARY KEY,
                worker_id INT NOT NULL,
                date DATE NOT NULL,
                check_in TIME,
                check_out TIME,
                status ENUM('present', 'absent', 'late', 'half_day') DEFAULT 'present',
                working_hours DECIMAL(4,2) DEFAULT 0.00,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (worker_id) REFERENCES workers(id) ON DELETE CASCADE
            )
        """)

        conn.commit()

        # Insert default admin if not exists
        cursor.execute("SELECT id FROM users WHERE username = 'admin'")
        if not cursor.fetchone():
            cursor.execute("""
                INSERT INTO users (username, password, role) VALUES ('admin', 'admin123', 'admin')
            """)
            conn.commit()
            print("[DB] Default admin created: username=admin, password=admin123")

        print("[DB] Database initialized successfully.")
        cursor.close()
        conn.close()

    except Error as e:
        print(f"[DB ERROR] Initialization failed: {e}")
