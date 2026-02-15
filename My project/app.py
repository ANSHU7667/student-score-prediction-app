from flask import Flask, request, redirect, session, render_template_string
from flask_sqlalchemy import SQLAlchemy
import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.tree import DecisionTreeClassifier

app = Flask(__name__)
app.secret_key = "secret123"

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# ---------------- DATABASE ----------------
class Student(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    course = db.Column(db.String(50))
    attendance = db.Column(db.Float)
    internal = db.Column(db.Float)
    assignment = db.Column(db.Float)
    predicted_score = db.Column(db.Float)
    risk = db.Column(db.String(50))

# ---------------- ML MODEL ----------------
X = np.array([
    [90, 85, 88],
    [60, 55, 58],
    [75, 70, 72],
    [40, 45, 42],
    [85, 80, 84]
])

y_score = np.array([88, 58, 72, 45, 83])
y_risk = np.array([0, 1, 0, 1, 0])

reg = LinearRegression()
clf = DecisionTreeClassifier()

reg.fit(X, y_score)
clf.fit(X, y_risk)

def predict(att, internal, assign):
    data = np.array([[att, internal, assign]])
    score = reg.predict(data)[0]
    risk_val = clf.predict(data)[0]
    return round(score, 2), "High Risk" if risk_val == 1 else "Low Risk"

# ---------------- LOGIN ----------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        if request.form['username'] == "admin" and request.form['password'] == "1234":
            session['user'] = "admin"
            return redirect('/')
    return render_template_string("""
    <body class="bg-dark text-white text-center">
    <h2 class="mt-5">Login</h2>
    <form method="POST" class="mt-3">
        <input name="username" placeholder="Username" class="form-control w-25 mx-auto"><br>
        <input type="password" name="password" placeholder="Password" class="form-control w-25 mx-auto"><br>
        <button class="btn btn-success">Login</button>
    </form>
    </body>
    """)

# ---------------- LOGOUT ----------------
@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect('/login')

# ---------------- DASHBOARD ----------------
@app.route('/')
def dashboard():
    if 'user' not in session:
        return redirect('/login')

    students = Student.query.all()

    total = len(students)
    avg = sum([s.predicted_score for s in students]) / total if total else 0
    high = len([s for s in students if s.risk == "High Risk"])
    low = len([s for s in students if s.risk == "Low Risk"])

    return render_template_string("""
    <!DOCTYPE html>
    <html>
    <head>
    <title>Dashboard</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    </head>

    <body class="bg-dark text-white">

    <div class="container mt-4">

    <h1 class="text-center mb-4">📊 Smart Academic Dashboard</h1>

    <div class="row text-center">
        <div class="col-md-4">
            <div class="card bg-primary p-3">
                <h4>Total Students</h4>
                <h2>{{total}}</h2>
            </div>
        </div>

        <div class="col-md-4">
            <div class="card bg-success p-3">
                <h4>Average Score</h4>
                <h2>{{avg}}</h2>
            </div>
        </div>

        <div class="col-md-4">
            <div class="card bg-danger p-3">
                <h4>High Risk</h4>
                <h2>{{high}}</h2>
            </div>
        </div>
    </div>

    <div class="mt-5">
        <canvas id="chart"></canvas>
    </div>

    <div class="mt-4">
        <a href="/add" class="btn btn-warning">➕ Add Student</a>
        <a href="/logout" class="btn btn-danger">Logout</a>
    </div>

    <table class="table table-dark table-striped mt-4">
    <tr>
    <th>Name</th><th>Course</th><th>Score</th><th>Risk</th>
    </tr>
    {% for s in students %}
    <tr>
    <td>{{s.name}}</td>
    <td>{{s.course}}</td>
    <td>{{s.predicted_score}}</td>
    <td>{{s.risk}}</td>
    </tr>
    {% endfor %}
    </table>

    </div>

    <script>
    new Chart(document.getElementById('chart'), {
        type: 'bar',
        data: {
            labels: ['High Risk', 'Low Risk'],
            datasets: [{
                label: 'Students',
                data: [{{high}}, {{low}}],
                backgroundColor: ['red', 'green']
            }]
        }
    });
    </script>

    </body>
    </html>
    """, students=students, total=total, avg=round(avg,2), high=high, low=low)

# ---------------- ADD STUDENT ----------------
@app.route('/add', methods=['GET', 'POST'])
def add():
    if 'user' not in session:
        return redirect('/login')

    if request.method == 'POST':
        name = request.form['name']
        course = request.form['course']
        att = float(request.form['attendance'])
        internal = float(request.form['internal'])
        assign = float(request.form['assignment'])

        score, risk = predict(att, internal, assign)

        s = Student(
            name=name,
            course=course,
            attendance=att,
            internal=internal,
            assignment=assign,
            predicted_score=score,
            risk=risk
        )

        db.session.add(s)
        db.session.commit()
        return redirect('/')

    return render_template_string("""
    <body class="bg-dark text-white text-center">
    <h2 class="mt-5">Add Student</h2>
    <form method="POST" class="mt-3">
        <input name="name" placeholder="Name" class="form-control w-25 mx-auto"><br>
        <input name="course" placeholder="Course" class="form-control w-25 mx-auto"><br>
        <input name="attendance" placeholder="Attendance" class="form-control w-25 mx-auto"><br>
        <input name="internal" placeholder="Internal Marks" class="form-control w-25 mx-auto"><br>
        <input name="assignment" placeholder="Assignment Marks" class="form-control w-25 mx-auto"><br>
        <button class="btn btn-success">Add</button>
    </form>
    </body>
    """)

# ---------------- RUN ----------------
if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)