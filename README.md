# Alok's Team Daily Attendance & Shift Tracker Portal

A containerized, lightweight web application built with **Python (Flask)**, **SQLIte**, and **Docker Compose** to track daily team punch-in/punch-out logs and working hours.

## Features
* **PIN-Based Punch In / Punch Out:** Secure 4-digit PIN authentication with IST timestamps.
* **Auto-Working Hours Calculation:** Automatically calculates total shift duration on log-out.
* **IP Audit Logging:** Captures client IP addresses to prevent proxy attendance.
* **CSV Report Export:** One-click download of attendance records for Excel/HR reporting.
* **Persistent Storage:** Uses Docker volumes so SQLIte data persists across container restarts.

## Quick Start
```bash
git clone https://github.com/YOUR_USERNAME/Alok-team-attendance.git
cd Alok-team-attendance
docker compose up -d --build
```
Access the portal at `http://<SERVER-IP>:8085`.
