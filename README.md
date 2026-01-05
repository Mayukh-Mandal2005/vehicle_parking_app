# 🚗 Vehicle Parking Management System

A full-stack **Vehicle Parking Management System** built using **Flask (Backend API)** and **Vue.js (Frontend UI)**.

The application allows users to reserve parking spots, manage parking sessions, view analytics, and export usage history, while admins can manage parking lots and monitor system usage.

---

## ✨ Features

### 👤 User Features
- User registration and login (JWT-based authentication)
- View available parking lots and spots
- Reserve a parking spot
- Occupy and release parking spots
- Cancel reservations
- View parking history
- Export parking usage as CSV (asynchronous job)
- Receive email notifications:
  - Daily reminders
  - Monthly reports

---

### 🛠 Admin Features
- Create and manage parking lots
- View occupancy and availability
- Monitor system analytics

---

### ⚙ Background Jobs
- Daily reminder emails
- Monthly activity reports (HTML email)
- CSV export as asynchronous batch job

---

## 🧱 Tech Stack (Mandatory Compliance)

| Layer          | Technology        |
|---------------|-------------------|
| Backend API   | Flask (Python)    |
| Frontend UI  | Vue.js            |
| Styling      | Bootstrap 5       |
| Database     | SQLite            |
| Caching      | Redis             |
| Async Jobs   | Celery + Redis    |
| Templates    | Jinja2 (entry point only) |
| Email        | SMTP (Gmail)      |

---

## 📁 Project Structure
```
vehicle-parking-app
├─ backend
│  ├─ app.py
│  ├─ cache_utils.py
│  ├─ celery_app.py
│  ├─ exports
│  ├─ important.txt
│  ├─ models
│  │  ├─ database.py
│  │  ├─ models.py
│  │  └─ __init__.py
│  ├─ routes
│  │  ├─ admin_routes.py
│  │  ├─ auth_routes.py
│  │  └─ user_routes.py
│  └─ tasks.py
├─ frontend
│  ├─ index.html
│  ├─ package-lock.json
│  ├─ package.json
│  ├─ public
│  │  └─ vite.svg
│  ├─ src
│  │  ├─ App.vue
│  │  ├─ assets
│  │  │  ├─ logo.png
│  │  │  └─ styles.css
│  │  ├─ components
│  │  │  └─ LotsList.vue
│  │  ├─ main.js
│  │  ├─ router
│  │  │  └─ index.js
│  │  ├─ services
│  │  │  └─ api.js
│  │  └─ views
│  │     ├─ AdminDashboard.vue
│  │     ├─ AdminLotSpots.vue
│  │     ├─ Login.vue
│  │     ├─ Register.vue
│  │     └─ UserDashboard.vue
│  └─ vite.config.js
├─ README.md
└─ requirements.txt

```


---

## 🖥 System Requirements

Make sure the following are installed:

- Python 3.9+
- Node.js 16+
- Redis
- Git
- WSL / Linux / macOS / Windows

---

## 🪟 Running the Project on Windows (WSL Required)

- This project uses Redis and Celery, which run most reliably on a Linux environment.
- Therefore, on Windows, the backend and background services are executed using WSL (Windows Subsystem for Linux).

- Why WSL is Used
    - Redis runs natively on Linux
    - Celery workers and Celery Beat are Linux-friendly
    - Ensures parity with production-like environments
    - Fully compliant with local demo requirements

### 🔧 WSL Setup (One-Time)

- Install WSL (Ubuntu recommended):
- Run the following command in powershell(as an administrator).
```bash
wsl --install
```
- Restart the system (if prompted)
- Open Ubuntu (WSL terminal)

### 📂 Project Location in WSL
- The project is accessed inside WSL via the Windows mount path:
```bash
/mnt/c/Users/<YourUsername>/vehicle-parking-app/
```

- Example:
```bash
cd /mnt/c/Users/MAYUKH/vehicle-parking-app/backend
```

### ▶ Running Services in WSL
- The following must be run inside WSL:
- Start Redis
```bash
redis-server
```
---

## 🔽 Step 1: Clone the Repository

```bash
git clone https://github.com/<your-username>/vehicle-parking-app.git
cd vehicle-parking-app
```

---

## 🔽 Step 2: Backend Setup(Flask)
- Create virtual environment
```bash
python -m venv venv
source venv/bin/activate   # Linux / WSL
venv\Scripts\activate      # Windows
```

- Install Dependencies
```bash
pip install -r requirements.txt
```

- Run Flask Server
```bash
python app.py
```


- Flask will start at:
```bash
http://localhost:5000
```
---

## Step 3: Background Jobs (Celery)

- Open two separate terminals in WSL.
- Terminal 1 – Celery Worker
```bash
python3 -m celery -A celery_app.celery worker --loglevel=info
```
- Terminal 2 – Celery Beat (Scheduler)
```bash
python3 -m celery -A celery_app.celery beat --loglevel=info
```
- These handle:
    - Daily reminders
    - Monthly reports
    - CSV export jobs

---

## Step 4: Email Configuration (Optional but Recommended)
- Set environment variables:
```bash
export SMTP_USER=your_email@gmail.com
export SMTP_PASS=your_app_password
```
- If not configured, emails are mocked in terminal output.

---

## Step 5: Frontend Setup (Vue.js)
```bash
cd frontend
npm install
npm run dev
```
Frontend will run at:
```bash
http://localhost:5173
```

---

## How to Use the Application
### 👤 User Flow
- Register or login
- View parking lots
- Reserve a spot
- Occupy when vehicle arrives
- Release when leaving
- Export parking history as CSV

### 🛠 Admin Flow
- Login as admin
- Create parking lots
- Monitor occupancy and analytics

## API Documentation
- API definition available in api.yaml
- Follows REST principles
- JWT-protected routes

## Database Design
- Entities
- User
- ParkingLot
- ParkingSpot
- Reservation

### Relationships
- User → Reservation (One-to-Many)
- ParkingLot → ParkingSpot (One-to-Many)
- ParkingSpot → Reservation (One-to-Many)
- ER diagram included in the project report.

## Security
- Password hashing
- JWT authentication
- Role-based access (user/admin)


## Local Demo Compatibility
- Fully runnable on local machine
- No external cloud services required
- Meets all course constraints

## Notes for Evaluation
- All background jobs are verifiable via logs
- CSV exports generated under /backend/exports
- Emails visible in sender inbox (if SMTP enabled)

## Author
- Mayukh Mandal
- Vehicle Parking Management System
- (App Dev Course Project)

---

### Note
- Originally developed as part of a college project.
- Actively maintained and improved independently.