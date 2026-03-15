import numpy as np
from joblib import load
from sklearn.metrics import accuracy_score
from flask import Flask, request, render_template, jsonify, session, redirect, url_for, flash
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

# Load the ensemble of RandomForest models
models = load('trained_models.joblib')

app = Flask(__name__)
app.secret_key = "your_secret_key"

# Connect to SQLite database and create users table
def setup_database():
    conn = sqlite3.connect('database/users.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (id INTEGER PRIMARY KEY, username TEXT UNIQUE, password TEXT)''')
    conn.commit()
    conn.close()

# Call the setup_database function
setup_database()

@app.route('/')
def homepage():
    return render_template('homepage.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = generate_password_hash(request.form['password'])
        conn = sqlite3.connect('database/users.db')
        c = conn.cursor()
        try:
            c.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, password))
            conn.commit()
            conn.close()
            flash('Registration successful. Please log in.')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            conn.close()
            flash('Username already exists. Please choose a different username.')
            return redirect(url_for('register'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        conn = sqlite3.connect('database/users.db')
        c = conn.cursor()
        c.execute("SELECT * FROM users WHERE username=?", (username,))
        user = c.fetchone()
        conn.close()
        if user and check_password_hash(user[2], password):
            session['username'] = username
            return redirect(url_for('home'))
        else:
            flash('Invalid username or password')
    return render_template('login.html')

@app.route('/home', methods=['GET'])
def home():
    if 'username' in session:
        return render_template('index.html')
    else:
        return redirect(url_for('login'))

@app.route('/predict', methods=['POST'])
def predict():
    if 'username' not in session:
        return redirect(url_for('login'))
    
    # Get the data from the form
    data = request.form.to_dict()
    X_test = np.array([[data['Glucose'], data['BloodPressure'], data['SkinThickness'],
                      data['Insulin'], data['BMI'], data['DiabetesPedigreeFunction'], data['Age']]])

    # Use the loaded models to make predictions
    predictions = [model.predict(X_test) for model in models]
    # Calculate ensemble prediction by averaging and rounding the predictions from all models
    ensemble_predictions = np.round(np.mean(predictions, axis=0))
    if int(ensemble_predictions[0]) == 0:
        result = 'The Patient Has a LOW Risk of Diabetes'
    else:
        result = 'The Patient Has a HIGH Risk of Diabetes'
    # Return the predictions as a JSON response
    return render_template('show-result.html', result='Diabetes Prediction: {}'.format(result))

# Add a new route for the measures page
@app.route('/measures')
def measures():
    return render_template('measures.html')

# Add a new route for about
@app.route('/about')
def about():
    return render_template('about.html')

# Add a new route for logout
@app.route('/logout')
def logout():
    session.pop('username', None)
    return redirect(url_for('homepage'))

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
