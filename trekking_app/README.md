# Trekking Management Application

A Flask + Jinja2 + Bootstrap + SQLite web app for managing treks, staff, and trekkers,
built to satisfy the "Trekking Management Application" assignment spec.

# Tech Stack
- Backend: Flask
- Templating: Jinja2, HTML, CSS, Bootstrap 5 (CDN)
- Database: SQLite via Flask-SQLAlchemy (tables created programmatically on first run)
- Auth/session: Flask-Login
- No JavaScript used for any core logic (Bootstrap's own bundle JS only powers modals/collapse)

# Setup

```bash
python3 -m venv venv
source venv/bin/activate        # venv\Scripts\activate on Windows
pip install -r requirements.txt
python app.py
```

Visit http://127.0.0.1:5000

On first run, the database `trekking.db` is created automatically and a default
Admin account is seeded:

- Email: `admin@trek.com`
- Password: `admin123`

# Roles

| Role | How to access |
|---|---|
| Admin | Pre-seeded (no self-registration) — log in with the credentials above |
| Trek Staff | Register at `/register`, choose "Trek Staff" — requires Admin approval before login works |
| User/Trekker | Register at `/register`, choose "User / Trekker" — active immediately |

# Application Flow

1. **Admin** logs in, creates treks (status starts `Pending`).
2. **Trek Staff** self-registers → status `pending` → Admin approves on the Staff page.
3. **Admin** assigns an approved staff member to a trek → trek status becomes `Approved`.
4. **Staff** opens their dashboard, sets the trek's status to `Open` so it becomes bookable,
   manages available slots, views the participant list, and later marks the trek `Closed`
   or `Completed`.
5. **Trekkers** self-register, browse/search/filter `Open` treks by name, location, or
   difficulty, and book a slot. Booking is blocked once slots hit zero (no overbooking) or if
   the trek isn't `Open`. Trekkers can view booking status/history and cancel a `Booked`
   booking (which frees the slot back up).
6. **Admin** dashboard shows totals (treks / users+staff / bookings), and Admin can search
   treks/staff/users, view all bookings, and blacklist any user or staff member.

# Project Structure

```
trekking_app/
├── app.py                 # App factory, DB init, admin seeding, login loader
├── extensions.py          # db, login_manager singletons
├── models.py               # User, Trek, Booking models
├── decorators.py           # role_required() access-control decorator
├── requirements.txt
├── routes/
│   ├── main.py             # public landing page
│   ├── auth.py             # register / login / logout
│   ├── admin.py             # admin dashboard, trek/staff/user management
│   ├── staff.py             # staff dashboard, trek updates
│   └── user.py             # trekker dashboard, browse/book/cancel/profile
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── auth/
│   ├── admin/
│   ├── staff/
│   └── user/
└── static/css/style.css
```

# Database Schema (ER Overview)

User (id, name, email, phone, password_hash, role[admin/staff/trekker], status, created_at)
 — single table for all three roles, differentiated by `role`.
 `status` doubles as: trekker → active/blacklisted; staff → pending/approved/blacklisted.

Trek (id, name, location, difficulty, duration, total_slots, available_slots,
 assigned_staff_id → User.id, status[Pending/Approved/Open/Closed/Completed],
 start_date, end_date, description)

Booking (id, user_id → User.id, trek_id → Trek.id, booking_date, status[Booked/Cancelled/Completed])

Relationships: User 1—N Trek (as staff), User 1—N Booking, Trek 1—N Booking.

# Notes for the Project Report
- Use this README's schema section as the basis for your ER diagram.
- No REST/JSON API endpoints are implemented (optional per spec) — everything is
  server-rendered Jinja2. Mention this in "Frameworks and libraries used."
- Overbooking prevention, staff-approval gating, and open-trek-only booking are enforced
  server-side in `routes/user.py`, `routes/staff.py`, and `decorators.py`.
