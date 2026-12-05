from flask import Flask, render_template, request, redirect, session, jsonify
import mysql.connector
import pickle
import uuid
import requests
import os
from decimal import Decimal, InvalidOperation
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)


app.secret_key = "DevaSetu_Project_Secure_2026!MyRandomKey"
# DATABASE CONNECTION
def get_db_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password=os.environ.get("DB_PASSWORD"),
        database="devasetu_db"
    )


# CREATE PAYMENT HISTORY TABLE
def create_payment_table():
    db = get_db_connection()
    cursor = db.cursor()
    try:
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS donation_payments (
                id INT AUTO_INCREMENT PRIMARY KEY,
                transaction_id VARCHAR(30) UNIQUE,
                devotee_name VARCHAR(100),
                email VARCHAR(150),
                amount DECIMAL(10,2),
                purpose VARCHAR(150),
                payment_method VARCHAR(50),
                payment_status VARCHAR(20),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        db.commit()
    finally:
        cursor.close()
        db.close()


# HOME PAGE
@app.route('/')
def home():
    return render_template('index.html')


# LOGIN
@app.route('/login', methods=['GET', 'POST'])
def login():
    message = ""

    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')

        try:
            db = get_db_connection()
            cursor = db.cursor(dictionary=True)

            cursor.execute(
                "SELECT * FROM users WHERE email = %s",
                (email,)
            )

            user = cursor.fetchone()
            cursor.close()
            db.close()

            if user and check_password_hash(user['password'], password):
                session['user_id'] = user['id']
                session['user_name'] = user['name']
                return redirect('/dashboard')

            message = "Invalid email or password!"

        except Exception as err:
            print("LOGIN ERROR:", err)
            message = "Something went wrong. Please try again."

    return render_template('login.html', message=message)


# REGISTRATION
@app.route('/register', methods=['GET', 'POST'])
def register():
    message = ""

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')

        if not name or not email or not password:
            return render_template(
                'register.html',
                message="Please fill in all fields."
            )

        try:
            db = get_db_connection()
            cursor = db.cursor()

            hashed_password = generate_password_hash(password)

            cursor.execute(
                "INSERT INTO users (name, email, password) VALUES (%s, %s, %s)",
                (name, email, hashed_password)
            )

            db.commit()
            cursor.close()
            db.close()

            message = "Registration Successful!"

        except Exception as err:
            print("REGISTRATION ERROR:", err)
            message = "Registration failed. Please try again."

    return render_template('register.html', message=message)


# DASHBOARD
@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect('/login')

    return render_template('dashboard.html')


# POOJA BOOKING
@app.route('/pooja', methods=['GET', 'POST'])
def pooja():
    message = ""

    if 'user_id' not in session:
        return redirect('/login')

    if request.method == 'POST':
        devotee_name = request.form.get('devotee_name', '').strip()
        email = request.form.get('email', '').strip()
        pooja_name = request.form.get('pooja_name', '').strip()
        booking_date = request.form.get('booking_date', '').strip()

        try:
            db = get_db_connection()
            cursor = db.cursor()

            cursor.execute("""
                INSERT INTO pooja_bookings
                (devotee_name, email, pooja_name, booking_date)
                VALUES (%s, %s, %s, %s)
            """, (devotee_name, email, pooja_name, booking_date))

            db.commit()
            cursor.close()
            db.close()

            message = "Pooja Booking Successful!"

        except Exception as err:
            print("POOJA BOOKING ERROR:", err)
            message = "Booking failed. Please try again."

    return render_template('pooja.html', message=message)


# DONATION PAGE
@app.route('/donation')
def donation():
    if 'user_id' not in session:
        return redirect('/login')

    return render_template('donation.html')



# OPEN DEMO PAYMENT PAGE
# POOJA BOOKING HISTORY
@app.route('/pooja-history')
def pooja_history():

    if 'user_id' not in session:
        return redirect('/login')

    db = None
    cursor = None

    try:
        db = get_db_connection()
        cursor = db.cursor(dictionary=True)

        # Get logged-in user's email
        cursor.execute(
            "SELECT email FROM users WHERE id = %s",
            (session['user_id'],)
        )

        user = cursor.fetchone()

        if not user:
            return redirect('/login')

        # Get only this user's booking history
        cursor.execute("""
            SELECT devotee_name, email, pooja_name, booking_date
            FROM pooja_bookings
            WHERE email = %s
            ORDER BY booking_date DESC
        """, (user['email'],))

        bookings = cursor.fetchall()

        return render_template(
            'history.html',
            bookings=bookings
        )

    except Exception as err:
        print("POOJA HISTORY ERROR:", err)
        return "Unable to load booking history."

    finally:
        if cursor:
            cursor.close()

        if db and db.is_connected():
            db.close()


# COMPLETE DEMO PAYMENT
@app.route('/complete-payment', methods=['POST'])
def complete_payment():
    if 'user_id' not in session:
        return redirect('/login')

    devotee_name = request.form.get('devotee_name', '').strip()
    email = request.form.get('email', '').strip()
    purpose = request.form.get('purpose', '').strip()
    payment_method = request.form.get('payment_method', '')
    payment_status = request.form.get('payment_status', '')

    allowed_methods = ['UPI', 'Debit/Credit Card', 'Net Banking']

    if payment_method not in allowed_methods:
        return "Invalid payment method."

    if payment_status not in ['Success', 'Failed']:
        return "Invalid payment status."

    try:
        amount = Decimal(request.form.get('amount', '0'))
    except (InvalidOperation, TypeError):
        return "Invalid donation amount."

    if not devotee_name or not email or not purpose:
        return "Invalid donation details."

    if amount <= 0 or amount > Decimal("1000000"):
        return "Invalid donation amount."

    transaction_id = "DS" + uuid.uuid4().hex[:12].upper()

    db = None
    cursor = None

    try:
        db = get_db_connection()
        cursor = db.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS donation_payments (
                id INT AUTO_INCREMENT PRIMARY KEY,
                transaction_id VARCHAR(30) UNIQUE,
                devotee_name VARCHAR(100),
                email VARCHAR(150),
                amount DECIMAL(10,2),
                purpose VARCHAR(150),
                payment_method VARCHAR(50),
                payment_status VARCHAR(20),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        if payment_status == 'Success':
            cursor.execute("""
                INSERT INTO donations
                (devotee_name, email, amount, purpose)
                VALUES (%s, %s, %s, %s)
            """, (devotee_name, email, amount, purpose))

        cursor.execute("""
            INSERT INTO donation_payments
            (transaction_id, devotee_name, email, amount,
             purpose, payment_method, payment_status)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (
            transaction_id,
            devotee_name,
            email,
            amount,
            purpose,
            payment_method,
            payment_status
        ))

        db.commit()

        return render_template(
            'payment_result.html',
            transaction_id=transaction_id,
            devotee_name=devotee_name,
            amount=amount,
            purpose=purpose,
            payment_method=payment_method,
            payment_status=payment_status
        )

    except Exception as err:
        print("PAYMENT ERROR:", err)

        if db and db.is_connected():
            db.rollback()

        return "Payment processing error. Please try again."

    finally:
        if cursor:
            cursor.close()

        if db and db.is_connected():
            db.close()


# AI CROWD PREDICTION
@app.route('/crowd', methods=['GET', 'POST'])
def crowd():
    if 'user_id' not in session:
        return redirect('/login')

    prediction = ""

    if request.method == 'POST':
        try:
            day_of_week = int(request.form.get('day_of_week'))
            is_festival = int(request.form.get('is_festival'))
            is_holiday = int(request.form.get('is_holiday'))
            month = int(request.form.get('month'))

            if not (
                1 <= day_of_week <= 7
                and is_festival in [0, 1]
                and is_holiday in [0, 1]
                and 1 <= month <= 12
            ):
                raise ValueError("Invalid prediction inputs")

            with open('ai/crowd_model.pkl', 'rb') as file:
                model = pickle.load(file)

            input_data = [[
                day_of_week,
                is_festival,
                is_holiday,
                month
            ]]

            prediction = model.predict(input_data)[0]

        except Exception as err:
            print("CROWD PREDICTION ERROR:", err)
            prediction = "Prediction Error"

    return render_template('crowd.html', prediction=prediction)


# OPEN CHATBOT PAGE
@app.route('/chatbot')
def chatbot():
    if 'user_id' not in session:
        return redirect('/login')

    return render_template('chatbot.html')
@app.route('/chat', methods=['POST'])
def chat():
    if 'user_id' not in session:
        return jsonify({'reply': 'Please log in first.'}), 401

    data = request.get_json(silent=True) or {}
    user_message = (data.get('message') or '').strip()

    if not user_message:
        return jsonify({'reply': 'Please type a message first.'}), 400

    try:
        system_prompt = """
        You are DevaSetu AI Assistant, a friendly and respectful
        assistant for a Smart Temple Management System.

        YOUR KNOWLEDGE:

        1. POOJA BOOKING:
        Explain how devotees can log in, select a pooja,
        enter their name, email and booking date, and submit.

        2. DONATIONS:
        Explain how devotees can enter their details,
        donation amount and donation purpose.

        3. PAYMENT:
        DevaSetu currently uses simulated payments.
        No real money is transferred.

        4. AI CROWD PREDICTION:
        DevaSetu uses a Random Forest machine learning model
        to estimate crowd levels using sample data,
        festivals, holidays and other inputs.
        These predictions are not live crowd counts.

        5. BLOCKCHAIN:
        DevaSetu demonstrates donation transparency
        using a Solidity smart contract.
        Do not claim real money is transferred on blockchain.

        6. FESTIVALS:
        Answer general questions about Indian temple festivals.
        Never invent specific festival dates.

        7. TEMPLE SERVICES:
        Explain available DevaSetu project features.
        Do not invent temple timings, pooja prices,
        booking records or temple-specific information.

        8. BEHAVIOUR:
        Be polite, respectful and helpful.
        Use simple English.
        Give clear and short answers.
        Never claim to have completed a booking or payment.
        """

        ollama_response = requests.post(
            'http://localhost:11434/api/chat',
            json={
                'model': 'gemma3:4b',
                'messages': [
                    {
                        'role': 'system',
                        'content': system_prompt
                    },
                    {
                        'role': 'user',
                        'content': user_message
                    }
                ],
                'stream': False
            },
            timeout=120
        )

        ollama_response.raise_for_status()

        reply = ollama_response.json()['message']['content']

        return jsonify({'reply': reply})

    except requests.exceptions.ConnectionError:
        return jsonify({
            'reply': 'Please start Ollama and try again.'
        }), 503

    except requests.exceptions.Timeout:
        return jsonify({
            'reply': 'The AI is taking too long. Please try again.'
        }), 504

    except Exception as err:
        print("CHATBOT ERROR:", err)

        return jsonify({
            'reply': 'Sorry, something went wrong. Please try again.'
        }), 500




# LOGOUT
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')


# RUN APPLICATION
if __name__ == '__main__':
    create_payment_table()
    app.run(debug=True)