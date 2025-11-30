# vehicle-parking-app
It is a multi-user app (one requires an administrator and other users) that manages different parking lots, parking spots and parked vehicles. Assume that this parking app is for 4-wheeler parking.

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