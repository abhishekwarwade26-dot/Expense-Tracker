

from flask import Flask, render_template, request, redirect, url_for, session, flash
import mysql.connector
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = 'your_secret_key'

# DB Config
db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="your-password",
    database="expense_tracker"
)
cursor = db.cursor(dictionary=True)

@app.route('/')
def home():
    return redirect(url_for('login'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['new-name']
        contact = request.form['new-contact']
        email = request.form['new-mail']
        username = request.form['new-username']
        password = generate_password_hash(request.form['new-password'])

        cursor.execute("INSERT INTO users (name, contact, email, username, password) VALUES (%s, %s, %s, %s, %s)",
                       (name, contact, email, username, password))
        db.commit()
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password_input = request.form['password']
        cursor.execute("SELECT * FROM users WHERE username=%s", (username,))
        user = cursor.fetchone()
        if user and check_password_hash(user['password'], password_input):
            session['user_id'] = user['id']
            session['username'] = user['username']
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password', 'error')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('dashboard.html')

@app.route('/add-expense', methods=['GET', 'POST'])
def add_expense():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    if request.method == 'POST':
        amount = request.form.get('amount')
        category = request.form.get('category')
        other = request.form.get('others')
        date = request.form.get('date')
        description = request.form.get('description')

        # If category selected is "Others", replace with text input
        if category == 'Others' and other.strip():
            category = other

        cursor.execute("""
            INSERT INTO expenses (user_id, amount, category, date, description)
            VALUES (%s, %s, %s, %s, %s)
        """, (session['user_id'], amount, category, date, description))
        db.commit()

        return redirect(url_for('view_expense'))

    return render_template('add_expense.html')


@app.route('/view-expense')
def view_expense():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    cursor.execute("SELECT * FROM expenses WHERE user_id = %s ORDER BY date DESC", (session['user_id'],))
    expenses = cursor.fetchall()

    return render_template('view_expenses.html', expenses=expenses)


#edit
@app.route('/edit-expense/<int:expense_id>', methods=['GET', 'POST'])
def edit_expense(expense_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))

    # Fetch the current expense
    cursor.execute("SELECT * FROM expenses WHERE id = %s AND user_id = %s", (expense_id, session['user_id']))
    expense = cursor.fetchone()

    if not expense:
        return "Expense not found or access denied", 404

    if request.method == 'POST':
        amount = request.form.get('amount')
        category = request.form.get('category')
        other = request.form.get('others')
        date = request.form.get('date')
        description = request.form.get('description')
        if category == 'Others' and other.strip():
            category = other

        cursor.execute("""
            UPDATE expenses
            SET amount = %s, category = %s, date = %s, description = %s
            WHERE id = %s AND user_id = %s
        """, (amount, category, date, description, expense_id, session['user_id']))
        db.commit()

        return redirect(url_for('view_expense'))

    return render_template('edit_expense.html', expense=expense)

#delete
@app.route('/delete-expense/<int:expense_id>', methods=['POST'])
def delete_expense(expense_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))

    # Delete only if the expense belongs to the user
    cursor.execute("DELETE FROM expenses WHERE id = %s AND user_id = %s", (expense_id, session['user_id']))
    db.commit()

    return redirect(url_for('view_expense'))




@app.route('/home', methods=['GET', 'POST'])
def home_dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    if request.method == 'POST':
        amount = float(request.form.get('amount'))
        category = request.form.get('category')
        type_ = request.form.get('type')
        description = f"{type_.capitalize()} - {category}"
        cursor.execute("""
            INSERT INTO expenses (user_id, amount, category, date, description, type)
            VALUES (%s, %s, %s, CURDATE(), %s, %s)
        """, (session['user_id'], amount, category, description, type_))
        db.commit()
        return redirect(url_for('home_dashboard'))

    # Fetch data for dashboard
    cursor.execute("SELECT * FROM expenses WHERE user_id = %s ORDER BY id DESC LIMIT 20", (session['user_id'],))
    transactions = cursor.fetchall()

    cursor.execute("SELECT SUM(amount) FROM expenses WHERE user_id = %s AND type = 'income'", (session['user_id'],))
    total_income = cursor.fetchone()['SUM(amount)'] or 0

    cursor.execute("SELECT SUM(amount) FROM expenses WHERE user_id = %s AND type = 'expense'", (session['user_id'],))
    total_expense = cursor.fetchone()['SUM(amount)'] or 0

    balance = total_income - total_expense

    return render_template('home_dashboard.html',
                           transactions=transactions,
                           income=total_income,
                           expense=total_expense,
                           balance=balance)




if __name__ == '__main__':
    app.run(debug=True)
