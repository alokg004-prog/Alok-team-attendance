import sqlite3, os, io, csv
from datetime import datetime, timezone, timedelta
from flask import Flask, render_template_string, request, redirect, url_for, Response

app = Flask(__name__)
DB_PATH = '/app/data/attendance.db'
IST = timezone(timedelta(hours=5, minutes=30))

def now_ist():
    return datetime.now(IST)

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS employees (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT UNIQUE NOT NULL,
                    role TEXT DEFAULT 'IT Team',
                    pin TEXT NOT NULL
                )""")
    c.execute("""CREATE TABLE IF NOT EXISTS logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    emp_id INTEGER,
                    emp_name TEXT,
                    date_str TEXT,
                    in_time TEXT,
                    out_time TEXT,
                    duration TEXT,
                    ip_addr TEXT
                )""")
    c.execute('SELECT COUNT(*) FROM employees')
    if c.fetchone()[0] == 0:
        sample = [('Alok', 'Team Lead', '1234'), ('Rahul', 'System Admin', '1111'), ('Priya', 'Support Engineer', '2222')]
        c.executemany('INSERT INTO employees (name, role, pin) VALUES (?, ?, ?)', sample)
    conn.commit()
    conn.close()

HTML = """
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>IT Alok's Team Daily Attendance</title>
    <style>
        body { font-family: 'Segoe UI', sans-serif; background: #0f172a; color: #f8fafc; margin: 0; padding: 25px; }
        .container { max-width: 960px; margin: auto; }
        .header { display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #334155; padding-bottom: 15px; margin-bottom: 25px; }
        h1 { color: #38bdf8; margin: 0; font-size: 24px; }
        .clock { font-size: 16px; color: #94a3b8; font-weight: bold; }
        .grid { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; margin-bottom: 25px; }
        .card { background: #1e293b; padding: 20px; border-radius: 10px; border: 1px solid #334155; }
        h2 { margin-top: 0; font-size: 18px; color: #e2e8f0; }
        select, input { width: 100%; padding: 10px; margin: 8px 0 15px 0; border-radius: 6px; border: 1px solid #475569; background: #0f172a; color: white; box-sizing: border-box; font-size: 15px; }
        .btn-group { display: flex; gap: 10px; }
        button, .btn { flex: 1; padding: 12px; border: none; border-radius: 6px; font-weight: bold; cursor: pointer; font-size: 15px; text-align: center; text-decoration: none; color: white; }
        .btn-in { background: #16a34a; }
        .btn-in:hover { background: #15803d; }
        .btn-out { background: #dc2626; }
        .btn-out:hover { background: #b91c1c; }
        .btn-add { background: #2563eb; width: 100%; }
        .btn-csv { background: #0284c7; padding: 8px 14px; font-size: 13px; }
        .msg { padding: 12px; border-radius: 6px; margin-bottom: 20px; font-weight: bold; }
        .ok { background: #064e3b; color: #6ee7b7; border: 1px solid #059669; }
        .err { background: #7f1d1d; color: #fca5a5; border: 1px solid #dc2626; }
        table { width: 100%; border-collapse: collapse; background: #1e293b; border-radius: 10px; overflow: hidden; }
        th, td { padding: 12px 14px; text-align: left; border-bottom: 1px solid #334155; font-size: 14px; }
        th { background: #020617; color: #94a3b8; }
        .badge-in { background: #16a34a; color: white; padding: 3px 8px; border-radius: 4px; font-size: 12px; }
        .badge-out { background: #475569; color: #e2e8f0; padding: 3px 8px; border-radius: 4px; font-size: 12px; }
    </style>
</head>
<body>
<div class="container">
    <div class="header">
        <h1>🕒 Alok's Team Daily Attendance Portal</h1>
        <div class="clock">{{ today }} | {{ time_now }} IST</div>
    </div>

    {% if msg %}
        <div class="msg {{ status }}">{{ msg }}</div>
    {% endif %}

    <div class="grid">
        <div class="card">
            <h2>Employee Punch In / Punch Out</h2>
            <form method="POST" action="/punch">
                <label>Select Team Member</label>
                <select name="emp_id" required>
                    {% for e in employees %}
                        <option value="{{ e[0] }}">{{ e[1] }} ({{ e[2] }})</option>
                    {% endfor %}
                </select>
                <label>4-Digit PIN (Default: 1234 / 1111 / 2222)</label>
                <input type="password" name="pin" maxlength="6" placeholder="Enter PIN" required>
                <div class="btn-group">
                    <button type="submit" name="action" value="IN" class="btn-in">✅ Log In (Punch In)</button>
                    <button type="submit" name="action" value="OUT" class="btn-out">🚪 Log Out (Punch Out)</button>
                </div>
            </form>
        </div>

        <div class="card">
            <h2>Add New Team Member</h2>
            <form method="POST" action="/add_emp">
                <input type="text" name="name" placeholder="Full Name (e.g. Amit Kumar)" required>
                <input type="text" name="role" placeholder="Role (e.g. Network Engineer)" required>
                <input type="password" name="pin" placeholder="Set 4-Digit PIN" required>
                <button type="submit" class="btn-add">+ Add Member</button>
            </form>
        </div>
    </div>

    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
        <h2 style="margin:0;">📋 Today's & Recent Attendance Logs</h2>
        <a href="/export" class="btn btn-csv">⬇️ Download CSV Report</a>
    </div>

    <table>
        <tr>
            <th>Date</th>
            <th>Employee</th>
            <th>Log In</th>
            <th>Log Out</th>
            <th>Total Hours</th>
            <th>System IP</th>
            <th>Status</th>
        </tr>
        {% for r in logs %}
        <tr>
            <td>{{ r[3] }}</td>
            <td><b>{{ r[2] }}</b></td>
            <td>{{ r[4] }}</td>
            <td>{{ r[5] or '--' }}</td>
            <td><b>{{ r[6] or 'Active' }}</b></td>
            <td style="color:#94a3b8;">{{ r[7] }}</td>
            <td>
                {% if not r[5] %}
                    <span class="badge-in">WORKING</span>
                {% else %}
                    <span class="badge-out">COMPLETED</span>
                {% endif %}
            </td>
        </tr>
        {% else %}
        <tr><td colspan="7" style="text-align:center; color:#94a3b8;">No attendance marked yet today.</td></tr>
        {% endfor %}
    </table>
</div>
</body>
</html>
"""

@app.route('/')
def index():
    init_db()
    conn = sqlite3.connect(DB_PATH)
    employees = conn.execute('SELECT id, name, role FROM employees ORDER BY name').fetchall()
    logs = conn.execute('SELECT * FROM logs ORDER BY id DESC LIMIT 30').fetchall()
    conn.close()
    dt = now_ist()
    return render_template_string(HTML, employees=employees, logs=logs,
                                  today=dt.strftime('%d %b %Y'), time_now=dt.strftime('%I:%M %p'),
                                  msg=request.args.get('msg'), status=request.args.get('status'))

@app.route('/punch', methods=['POST'])
def punch():
    emp_id = request.form.get('emp_id')
    pin = request.form.get('pin')
    action = request.form.get('action')
    ip_addr = request.remote_addr
    dt = now_ist()
    date_str = dt.strftime('%Y-%m-%d')
    time_str = dt.strftime('%H:%M:%S')

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('SELECT name, pin FROM employees WHERE id=?', (emp_id,))
    emp = c.fetchone()
    if not emp or emp[1] != pin:
        conn.close()
        return redirect(url_for('index', msg='❌ Incorrect PIN! Please try again.', status='err'))

    emp_name = emp[0]
    c.execute('SELECT id, in_time FROM logs WHERE emp_id=? AND date_str=? AND out_time IS NULL', (emp_id, date_str))
    active = c.fetchone()

    if action == 'IN':
        if active:
            conn.close()
            return redirect(url_for('index', msg=f'⚠️ {emp_name} is already logged in at {active[1]}!', status='err'))
        c.execute('INSERT INTO logs (emp_id, emp_name, date_str, in_time, ip_addr) VALUES (?, ?, ?, ?, ?)',
                  (emp_id, emp_name, date_str, time_str, ip_addr))
        conn.commit()
        conn.close()
        return redirect(url_for('index', msg=f'✅ {emp_name} Logged In at {time_str}', status='ok'))
    else:
        if not active:
            conn.close()
            return redirect(url_for('index', msg=f'⚠️ {emp_name} has not logged in yet today!', status='err'))
        t1 = datetime.strptime(active[1], '%H:%M:%S')
        t2 = datetime.strptime(time_str, '%H:%M:%S')
        diff = t2 - t1
        hrs, rem = divmod(max(0, int(diff.total_seconds())), 3600)
        mins = rem // 60
        dur = f'{hrs}h {mins}m'
        c.execute('UPDATE logs SET out_time=?, duration=? WHERE id=?', (time_str, dur, active[0]))
        conn.commit()
        conn.close()
        return redirect(url_for('index', msg=f'🚪 {emp_name} Logged Out at {time_str} (Worked: {dur})', status='ok'))

@app.route('/add_emp', methods=['POST'])
def add_emp():
    name = request.form.get('name').strip()
    role = request.form.get('role').strip()
    pin = request.form.get('pin').strip()
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute('INSERT INTO employees (name, role, pin) VALUES (?, ?, ?)', (name, role, pin))
        conn.commit()
        msg, status = f'✅ Added {name} ({role}) to team!', 'ok'
    except sqlite3.IntegrityError:
        msg, status = f'⚠️ {name} already exists!', 'err'
    conn.close()
    return redirect(url_for('index', msg=msg, status=status))

@app.route('/export')
def export_csv():
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute('SELECT date_str, emp_name, in_time, out_time, duration, ip_addr FROM logs ORDER BY id DESC').fetchall()
    conn.close()
    si = io.StringIO()
    cw = csv.writer(si)
    cw.writerow(['Date', 'Employee Name', 'Log In Time', 'Log Out Time', 'Total Duration', 'System IP'])
    cw.writerows(rows)
    return Response(si.getvalue(), mimetype='text/csv', headers={'Content-Disposition': 'attachment;filename=alok_team_attendance.csv'})

if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=8080)
