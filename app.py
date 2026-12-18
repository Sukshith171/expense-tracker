from flask import Flask, render_template, request, redirect, url_for, flash, g
import sqlite3, os
from pathlib import Path
from datetime import datetime
from flask.cli import with_appcontext
import click

BASE_DIR = Path(__file__).parent
DATABASE = BASE_DIR / 'expenses.db'

app = Flask(__name__)
app.secret_key = 'dev-secret-key-v2'

def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(str(DATABASE))
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA foreign_keys = ON;')
    return db

@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

def init_db():
    with app.app_context():
        db = get_db()
        with open(BASE_DIR / 'schema.sql', 'r') as f:
            db.executescript(f.read())
        db.commit()

@click.command('init-db')
@with_appcontext
def init_db_command():
    init_db()
    click.echo('Initialized the database and seeded categories.')

app.cli.add_command(init_db_command)

@app.route('/')
def index():
    db = get_db()
    # recent expenses
    cur = db.execute('''SELECT e.id, e.title, e.amount, e.date, e.notes,
                               u.id as user_id, u.name as user_name,
                               c.name as category_name
                        FROM expenses e
                        JOIN users u ON e.user_id = u.id
                        JOIN categories c ON e.category_id = c.id
                        ORDER BY date(e.date) DESC
                        LIMIT 100''')
    expenses = cur.fetchall()
    # total sum
    total = db.execute('SELECT IFNULL(SUM(amount),0) as total FROM expenses').fetchone()['total']
    # per-user monthly average: compute monthly sums per user then avg
    per_user_avg = db.execute("""
    SELECT u.id as user_id, u.name as user_name, ROUND(AVG(monthly_total),2) as average_monthly
    FROM (
        SELECT user_id, strftime('%Y-%m', date) as month, SUM(amount) as monthly_total
        FROM expenses
        GROUP BY user_id, strftime('%Y-%m', date)
    ) me
    JOIN users u ON u.id = me.user_id
    GROUP BY u.id, u.name
    """).fetchall()
    return render_template('index.html', expenses=expenses, total=total, per_user_avg=per_user_avg)

# Users routes
@app.route('/users')
def users_list():
    db = get_db()
    users = db.execute('SELECT * FROM users ORDER BY id').fetchall()
    return render_template('users.html', users=users)

@app.route('/users/add', methods=['GET','POST'])
def add_user():
    if request.method == 'POST':
        name = request.form['name'].strip()
        email = request.form.get('email','').strip()
        if not name:
            flash('Name is required.')
            return redirect(url_for('add_user'))
        db = get_db()
        db.execute('INSERT INTO users (name,email) VALUES (?,?)', (name, email or None))
        db.commit()
        flash('User added.')
        return redirect(url_for('users_list'))
    return render_template('add_user.html')

@app.route('/users/delete/<int:user_id>', methods=['POST'])
def delete_user(user_id):
    db = get_db()
    db.execute('DELETE FROM users WHERE id = ?', (user_id,))
    db.commit()
    flash('User deleted (and their expenses, if any).')
    return redirect(url_for('users_list'))

# Expenses routes
@app.route('/expenses/add', methods=['GET','POST'])
def add_expense():
    db = get_db()
    if request.method == 'POST':
        title = request.form['title'].strip()
        amount = request.form['amount'].strip()
        user_id = request.form.get('user_id')
        category_id = request.form.get('category_id')
        date = request.form.get('date') or datetime.today().strftime('%Y-%m-%d')
        notes = request.form.get('notes','').strip()
        error = None
        try:
            amount_val = float(amount)
        except:
            error = 'Amount must be a number.'
        if not title:
            error = 'Title is required.'
        if not user_id or not category_id:
            error = 'Select user and category.'
        if error:
            flash(error)
            return redirect(url_for('add_expense'))
        db.execute('INSERT INTO expenses (user_id, category_id, title, amount, date, notes) VALUES (?,?,?,?,?,?)',
                   (user_id, category_id, title, amount_val, date, notes))
        db.commit()
        flash('Expense added.')
        return redirect(url_for('index'))
    users = db.execute('SELECT * FROM users').fetchall()
    categories = db.execute('SELECT * FROM categories').fetchall()
    return render_template('add_expense.html', users=users, categories=categories)

@app.route('/expenses/edit/<int:expense_id>', methods=['GET','POST'])
def edit_expense(expense_id):
    db = get_db()
    cur = db.execute('SELECT * FROM expenses WHERE id = ?', (expense_id,))
    exp = cur.fetchone()
    if not exp:
        flash('Expense not found.')
        return redirect(url_for('index'))
    if request.method == 'POST':
        title = request.form['title'].strip()
        amount = request.form['amount'].strip()
        user_id = request.form.get('user_id')
        category_id = request.form.get('category_id')
        date = request.form.get('date') or exp['date']
        notes = request.form.get('notes','').strip()
        error = None
        try:
            amount_val = float(amount)
        except:
            error = 'Amount must be a number.'
        if not title:
            error = 'Title is required.'
        if error:
            flash(error)
            return redirect(url_for('edit_expense', expense_id=expense_id))
        db.execute('UPDATE expenses SET user_id=?, category_id=?, title=?, amount=?, date=?, notes=? WHERE id=?',
                   (user_id, category_id, title, amount_val, date, notes, expense_id))
        db.commit()
        flash('Expense updated.')
        return redirect(url_for('index'))
    users = db.execute('SELECT * FROM users').fetchall()
    categories = db.execute('SELECT * FROM categories').fetchall()
    return render_template('edit_expense.html', expense=exp, users=users, categories=categories)

@app.route('/expenses/delete/<int:expense_id>', methods=['POST'])
def delete_expense(expense_id):
    db = get_db()
    db.execute('DELETE FROM expenses WHERE id = ?', (expense_id,))
    db.commit()
    flash('Expense deleted.')
    return redirect(url_for('index'))

# Simple report page for per-user monthly averages table
@app.route('/reports/per_user_avg')
def report_per_user_avg():
    db = get_db()
    rows = db.execute("""
    SELECT u.id as user_id, u.name as user_name, ROUND(AVG(monthly_total),2) as average_monthly
    FROM (
        SELECT user_id, strftime('%Y-%m', date) as month, SUM(amount) as monthly_total
        FROM expenses
        GROUP BY user_id, strftime('%Y-%m', date)
    ) me
    JOIN users u ON u.id = me.user_id
    GROUP BY u.id, u.name
    """).fetchall()
    return render_template('report_avg.html', rows=rows)

if __name__ == '__main__':
    app.run(debug=True)
