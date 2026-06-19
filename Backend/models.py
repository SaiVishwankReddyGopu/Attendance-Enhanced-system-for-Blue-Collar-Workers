# models.py - Data models and database query helpers

from database import get_connection
from datetime import datetime, date

# ─────────────────────────── USER / AUTH ───────────────────────────

def find_user(username, password):
    """Find user by username and password. Returns dict or None."""
    conn = get_connection()
    if not conn:
        return None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT id, username, role FROM users WHERE username=%s AND password=%s",
            (username, password)
        )
        return cursor.fetchone()
    finally:
        cursor.close()
        conn.close()

def create_user(username, password, role='worker'):
    """Insert a new user into the users table."""
    conn = get_connection()
    if not conn:
        return False
    try:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO users (username, password, role) VALUES (%s, %s, %s)",
            (username, password, role)
        )
        conn.commit()
        return True
    except Exception as e:
        print(f"[MODEL ERROR] create_user: {e}")
        return False
    finally:
        cursor.close()
        conn.close()

# ─────────────────────────── WORKERS ───────────────────────────

def create_worker(name, phone, contractor, shift, username, password):
    """Register a new worker (also creates user account)."""
    conn = get_connection()
    if not conn:
        return False, "DB connection failed"
    try:
        cursor = conn.cursor()
        # Create user account first
        cursor.execute(
            "INSERT INTO users (username, password, role) VALUES (%s, %s, 'worker')",
            (username, password)
        )
        # Create worker profile
        cursor.execute(
            """INSERT INTO workers (name, phone, contractor, shift, username, password)
               VALUES (%s, %s, %s, %s, %s, %s)""",
            (name, phone, contractor, shift, username, password)
        )
        conn.commit()
        return True, "Worker registered successfully"
    except Exception as e:
        conn.rollback()
        return False, str(e)
    finally:
        cursor.close()
        conn.close()

def get_all_workers():
    """Fetch all workers."""
    conn = get_connection()
    if not conn:
        return []
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT id, name, phone, contractor, shift, username, created_at FROM workers")
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()

def get_worker_by_username(username):
    """Get worker record by username."""
    conn = get_connection()
    if not conn:
        return None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT id, name, phone, contractor, shift, username FROM workers WHERE username=%s",
            (username,)
        )
        return cursor.fetchone()
    finally:
        cursor.close()
        conn.close()

def get_worker_by_id(worker_id):
    """Get worker record by ID."""
    conn = get_connection()
    if not conn:
        return None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT id, name, phone, contractor, shift, username FROM workers WHERE id=%s",
            (worker_id,)
        )
        return cursor.fetchone()
    finally:
        cursor.close()
        conn.close()

# ─────────────────────────── ATTENDANCE ───────────────────────────

def mark_attendance(worker_id, check_in, check_out=None, status='present'):
    """Insert or update today's attendance record for a worker."""
    conn = get_connection()
    if not conn:
        return False, "DB connection failed"
    try:
        today = date.today()
        working_hours = 0.0

        # Calculate working hours if check_out provided
        if check_in and check_out:
            fmt = "%H:%M"
            try:
                ci = datetime.strptime(check_in, fmt)
                co = datetime.strptime(check_out, fmt)
                working_hours = round((co - ci).seconds / 3600, 2)
            except Exception:
                working_hours = 0.0

        # Determine late status (after 09:00 = late)
        if check_in and status == 'present':
            try:
                ci_hour = int(check_in.split(":")[0])
                if ci_hour >= 9:
                    status = 'late'
            except Exception:
                pass

        cursor = conn.cursor()
        # Upsert: update if record exists for today, else insert
        cursor.execute(
            "SELECT id FROM attendance WHERE worker_id=%s AND date=%s",
            (worker_id, today)
        )
        existing = cursor.fetchone()

        if existing:
            cursor.execute(
                """UPDATE attendance SET check_in=%s, check_out=%s, status=%s, working_hours=%s
                   WHERE worker_id=%s AND date=%s""",
                (check_in, check_out, status, working_hours, worker_id, today)
            )
        else:
            cursor.execute(
                """INSERT INTO attendance (worker_id, date, check_in, check_out, status, working_hours)
                   VALUES (%s, %s, %s, %s, %s, %s)""",
                (worker_id, today, check_in, check_out, status, working_hours)
            )

        conn.commit()
        return True, "Attendance marked successfully"
    except Exception as e:
        return False, str(e)
    finally:
        cursor.close()
        conn.close()

def get_attendance_history(worker_id, limit=30):
    """Fetch recent attendance records for a worker."""
    conn = get_connection()
    if not conn:
        return []
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """SELECT a.*, w.name as worker_name FROM attendance a
               JOIN workers w ON a.worker_id = w.id
               WHERE a.worker_id=%s ORDER BY a.date DESC LIMIT %s""",
            (worker_id, limit)
        )
        rows = cursor.fetchall()
        # Convert date/time objects to strings for JSON serialization
        for row in rows:
            row['date'] = str(row['date'])
            row['check_in'] = str(row['check_in']) if row['check_in'] else None
            row['check_out'] = str(row['check_out']) if row['check_out'] else None
            row['created_at'] = str(row['created_at'])
        return rows
    finally:
        cursor.close()
        conn.close()

def get_all_attendance_today():
    """Get today's attendance for all workers."""
    conn = get_connection()
    if not conn:
        return []
    try:
        today = date.today()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """SELECT a.*, w.name, w.shift FROM attendance a
               JOIN workers w ON a.worker_id = w.id
               WHERE a.date=%s ORDER BY a.check_in""",
            (today,)
        )
        rows = cursor.fetchall()
        for row in rows:
            row['date'] = str(row['date'])
            row['check_in'] = str(row['check_in']) if row['check_in'] else None
            row['check_out'] = str(row['check_out']) if row['check_out'] else None
            row['created_at'] = str(row['created_at'])
        return rows
    finally:
        cursor.close()
        conn.close()

def get_attendance_stats():
    """Return summary stats for admin dashboard."""
    conn = get_connection()
    if not conn:
        return {}
    try:
        today = date.today()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("SELECT COUNT(*) as total FROM workers")
        total_workers = cursor.fetchone()['total']

        cursor.execute(
            "SELECT COUNT(*) as present FROM attendance WHERE date=%s AND status IN ('present','late')",
            (today,)
        )
        today_present = cursor.fetchone()['present']

        return {
            "total_workers": total_workers,
            "today_present": today_present,
            "today_absent": total_workers - today_present
        }
    finally:
        cursor.close()
        conn.close()

def get_worker_attendance_summary(worker_id):
    """Get percentage and summary for a specific worker."""
    conn = get_connection()
    if not conn:
        return {}
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT COUNT(*) as total FROM attendance WHERE worker_id=%s",
            (worker_id,)
        )
        total = cursor.fetchone()['total'] or 1

        cursor.execute(
            "SELECT COUNT(*) as present FROM attendance WHERE worker_id=%s AND status IN ('present','late')",
            (worker_id,)
        )
        present = cursor.fetchone()['present']

        cursor.execute(
            "SELECT SUM(working_hours) as total_hours FROM attendance WHERE worker_id=%s",
            (worker_id,)
        )
        hours = cursor.fetchone()['total_hours'] or 0

        return {
            "total_days": total,
            "present_days": present,
            "attendance_percentage": round((present / total) * 100, 1),
            "total_working_hours": float(hours)
        }
    finally:
        cursor.close()
        conn.close()
