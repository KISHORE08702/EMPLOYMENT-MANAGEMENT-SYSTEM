from flask import Flask, url_for, request, session, g
from flask.templating import render_template
from werkzeug.utils import redirect, secure_filename
from database import get_database
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
import os
import sqlite3

app = Flask(__name__)

app.config['SECRET_KEY'] = "your_secret_key_here"

UPLOAD_FOLDER = 'static/uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER


def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@app.teardown_appcontext
def close_database(error):
    if hasattr(g, 'crudapplication_db'):
        g.crudapplication_db.close()


def get_current_user():
    user = None
    if 'user' in session:
        user = session['user']
        db = get_database()
        user_cur = db.execute('select * from users where name = ?', [user])
        user = user_cur.fetchone()
    return user


@app.route('/')
def index():
    user = get_current_user()
    return render_template('home.html', user=user)


@app.route('/login', methods=["POST", "GET"])
def login():
    user = get_current_user()
    error = None
    db = get_database()

    if request.method == 'POST':
        name = request.form['name']
        password = request.form['password']

        user_cursor = db.execute('select * from users where name = ?', [name])
        user = user_cursor.fetchone()

        if user:
            if check_password_hash(user['password'], password):
                session['user'] = user['name']
                return redirect(url_for('dashboard'))
            else:
                error = "Username or Password did not match, Try again."
        else:
            error = 'Username or password did not match, Try again.'

    return render_template('login.html', loginerror=error, user=user)


@app.route('/register', methods=["POST", "GET"])
def register():
    user = get_current_user()
    db = get_database()

    if request.method == 'POST':
        name = request.form['name']
        password = request.form['password']
        hashed_password = generate_password_hash(password)

        dbuser_cur = db.execute('select * from users where name = ?', [name])
        existing_username = dbuser_cur.fetchone()

        if existing_username:
            return render_template(
                'register.html',
                registererror='Username already taken , try different username.'
            )

        db.execute('insert into users (name, password) values (?, ?)',
                   [name, hashed_password])
        db.commit()
        return redirect(url_for('index'))

    return render_template('register.html', user=user)


@app.route('/dashboard', methods=["GET", "POST"])
@login_required
def dashboard():
    user = get_current_user()
    db = get_database()

    if request.method == "POST":
        keyword = request.form['keyword']

        emp_cur = db.execute(
            "SELECT * FROM emp WHERE empid LIKE ? OR name LIKE ?",
            ('%' + keyword + '%', '%' + keyword + '%')
        )
    else:
        emp_cur = db.execute("SELECT * FROM emp")

    allemp = emp_cur.fetchall()

    return render_template('dashboard.html', user=user, allemp=allemp)


@app.route('/addnewemployee', methods=["POST", "GET"])
@login_required
def addnewemployee():
    user = get_current_user()

    if request.method == "POST":

        # NEW FIELD ADDED
        empid = request.form['empid']

        name = request.form['name']
        email = request.form['email']
        phone = request.form['phone']
        address = request.form['address']

        image = request.files['image']
        filename = None

        if image and image.filename != "" and allowed_file(image.filename):
            filename = secure_filename(image.filename)
            image.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

        db = get_database()

        # UPDATED INSERT QUERY
        db.execute(
            'insert into emp (empid,name,email,phone,address,image,total_projects,total_test_case,total_defects_found,total_defects_pending) values (?,?,?,?,?,?,0,0,0,0)',
            [empid, name, email, phone, address, filename]
        )

        db.commit()

        return redirect(url_for('dashboard'))

    return render_template('addnewemployee.html', user=user)


@app.route('/singleemployee/<int:empid>')
@login_required
def singleemployee(empid):
    user = get_current_user()
    db = get_database()
    emp_cur = db.execute('select * from emp where empid = ?', [empid])
    single_emp = emp_cur.fetchone()
    return render_template('singleemployee.html',
                           user=user,
                           single_emp=single_emp)


@app.route('/fetchone/<int:empid>')
@login_required
def fetchone(empid):
    user = get_current_user()
    db = get_database()
    emp_cur = db.execute('select * from emp where empid = ?', [empid])
    single_emp = emp_cur.fetchone()
    return render_template('updateemployee.html',
                           user=user,
                           single_emp=single_emp)


@app.route('/updateemployee', methods=["POST"])
@login_required
def updateemployee():

    empid = request.form['empid']
    name = request.form['name']
    email = request.form['email']
    phone = request.form['phone']
    address = request.form['address']

    total_projects = request.form['total_projects']
    total_test_case = request.form['total_test_case']
    total_defects_found = request.form['total_defects_found']
    total_defects_pending = request.form['total_defects_pending']

    db = get_database()

    db.execute('''
        update emp set
        name=?,
        email=?,
        phone=?,
        address=?,
        total_projects=?,
        total_test_case=?,
        total_defects_found=?,
        total_defects_pending=?
        where empid=?
    ''',
    (
        name,
        email,
        phone,
        address,
        total_projects,
        total_test_case,
        total_defects_found,
        total_defects_pending,
        empid
    ))

    db.commit()

    return redirect(url_for('singleemployee', empid=empid))


@app.route('/deleteemp/<int:empid>', methods=["GET", "POST"])
@login_required
def deleteemp(empid):
    user = get_current_user()

    db = get_database()
    db.execute('delete from emp where empid = ?', [empid])
    db.commit()

    return redirect(url_for('dashboard'))


@app.route('/logout')
@login_required
def logout():
    session.pop('user', None)
    return redirect(url_for('index'))


if __name__ == '__main__':
    app.run(debug=True)

