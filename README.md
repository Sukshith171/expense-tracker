# Expense Tracker v2 (Flask + SQLite) - Users + Categories + Expenses

This project is an upgraded expense tracker with normalized database design:
- users table (with name + email)
- categories table (pre-seeded)
- expenses table (references users and categories)

Features:
- Add / view / edit / delete users and expenses
- Expenses include user and category dropdowns
- Per-user monthly average expense calculation shown on dashboard
- Database init command seeds categories automatically

Quick start:
1. (Optional) Create a virtualenv and activate it.
2. pip install -r requirements.txt
3. Initialize DB: python -m flask --app app init-db
4. Run: python -m flask --app app run
5. Open http://127.0.0.1:5000
