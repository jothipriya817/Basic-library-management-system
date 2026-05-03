from flask import Flask, request, jsonify, redirect, session
import sqlite3, os, random
from datetime import datetime, timedelta

app = Flask(__name__)
app.secret_key = "secret123"

DB_NAME = "library_ui_final.db"

def connect_db():
    return sqlite3.connect(DB_NAME)

# ---------------- INIT DATABASE ----------------
def init_db():
    if os.path.exists(DB_NAME):
        return

    conn = connect_db()
    cur = conn.cursor()

    cur.execute('''CREATE TABLE members (
        id INTEGER PRIMARY KEY,
        name TEXT,
        barcode TEXT UNIQUE,
        roll TEXT,
        dept TEXT,
        year TEXT,
        sem TEXT,
        dob TEXT
    )''')

    cur.execute('''CREATE TABLE books (
        id INTEGER PRIMARY KEY,
        title TEXT,
        quantity INTEGER
    )''')

    cur.execute('''CREATE TABLE loans (
        id INTEGER PRIMARY KEY,
        member_barcode TEXT,
        book_id INTEGER,
        issue_date TEXT,
        due_date TEXT,
        returned INTEGER DEFAULT 0
    )''')

    students = [
    ("Arun","21CS001","CSE","1st Year","Sem 1","2004-05-10"),
    ("Priya","21CS002","CSE","2nd Year","Sem 3","2003-03-15"),
    ("Rahul","21AI003","AI&DS","3rd Year","Sem 5","2002-08-20"),
    ("Divya","21AI004","AI&DS","1st Year","Sem 1","2004-11-02"),
    ("Karthik","21IT005","IT","4th Year","Sem 7","2001-06-25")
    ]

    for i, s in enumerate(students):
        cur.execute("INSERT INTO members VALUES (?,?,?,?,?,?,?,?)",
        (i+1, s[0], f"BC{i+1:03}", s[1], s[2], s[3], s[4], s[5]))

    books = ["📘 DBMS","🐍 Python","☕ Java","🤖 AI","📊 ML","🌐 Networks","💻 OS","☁️ Cloud","🔐 Security"]
    for i, b in enumerate(books):
        cur.execute("INSERT INTO books VALUES (?,?,?)",(i+1,b,20))

    cur.execute("SELECT barcode FROM members")
    for (barcode,) in cur.fetchall():
        for bid in random.sample(range(1,10), 3):
            issue = datetime.now().date() - timedelta(days=random.randint(1,10))
            due = issue + timedelta(days=7)
            cur.execute("INSERT INTO loans(member_barcode,book_id,issue_date,due_date) VALUES (?,?,?,?)",
                        (barcode,bid,issue,due))

    conn.commit()
    conn.close()

# ---------------- FINE ----------------
def fine(d):
    today = datetime.now().date()
    due = datetime.strptime(d,"%Y-%m-%d").date()
    return max(0,(today-due).days*5)

# ---------------- LOGIN ----------------
@app.route('/')
def home():
    return """
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <div class="d-flex justify-content-center align-items-center vh-100 bg-dark">
    <div class="card p-4 text-center">
    <h2>🔐 Admin Login</h2>
    <input id=u class="form-control my-2" placeholder="Username">
    <input id=p type=password class="form-control my-2" placeholder="Password">
    <button class="btn btn-primary" onclick="login()">Login</button>
    </div></div>

    <script>
    function login(){
    fetch('/login',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({u:u.value,p:p.value})})
    .then(r=>r.text()).then(d=>{ if(d=='ok') location='/dashboard'; else alert('Invalid');})
    }
    </script>
    """

@app.route('/login',methods=['POST'])
def login():
    d=request.json
    if d['u']=="admin" and d['p']=="admin123":
        session['ok']=1
        return "ok"
    return "fail"

# ---------------- DASHBOARD ----------------
@app.route('/dashboard')
def dash():
    if not session.get('ok'): return redirect('/')
    return """
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">

    <div class="container mt-4">
    <h1 class="text-center mb-4">📚 Library Management System</h1>

    <div class="card p-3 mb-3">
    <h4>🔍 Search Student</h4>
    <input id=q class="form-control" placeholder="Enter Name or Barcode">
    <button class="btn btn-primary mt-2" onclick="search()">Search</button>

    <div id=info></div>

    <table class="table table-bordered mt-3" id=t></table>
    </div>

    <div class="card p-3 mb-3">
    <h4>➕ Add Book</h4>
    <select id=book class="form-control">
    <option value=1>📘 DBMS</option>
    <option value=2>🐍 Python</option>
    <option value=3>☕ Java</option>
    <option value=4>🤖 AI</option>
    <option value=5>📊 ML</option>
    <option value=6>🌐 Networks</option>
    <option value=7>💻 OS</option>
    <option value=8>☁️ Cloud</option>
    <option value=9>🔐 Security</option>
    </select>
    <button class="btn btn-success mt-2" onclick="add()">Add Book</button>
    </div>

    <div class="card p-3">
    <h4>💰 Return Book (Pay Fine)</h4>
    <input id=loan class="form-control" placeholder="Enter Loan ID">
    <button class="btn btn-warning mt-2" onclick="ret()">Return Book</button>
    </div>

    </div>

    <script>
    let bc="";

    function search(){
    fetch('/data?q='+q.value)
    .then(r=>r.json()).then(d=>{
    if(d.length==0){alert("❌ Not Found");return;}

    bc=d[0].barcode;

    // ✅ VERTICAL FORMAT HERE
    info.innerHTML = `
    <div class="card p-3 mt-3 shadow">
        <h5 class="text-primary">👨‍🎓 Student Details</h5>
        <p class="fs-5"><b>👤 Name:</b> ${d[0].name}</p>
        <p class="fs-5"><b>🎓 Roll No:</b> ${d[0].roll}</p>
        <p class="fs-5"><b>🏫 Department:</b> ${d[0].dept}</p>
        <p class="fs-5"><b>📅 Year:</b> ${d[0].year}</p>
        <p class="fs-5"><b>📚 Semester:</b> ${d[0].sem}</p>
        <p class="fs-5"><b>🎂 Date of Birth:</b> ${d[0].dob}</p>
    </div>
    `;

    t.innerHTML="<tr><th>ID</th><th>Book</th><th>Issue</th><th>Due</th><th>Fine</th></tr>";

    d.forEach(x=>{
    t.innerHTML+=`<tr><td>${x.id}</td><td>${x.title}</td><td>${x.issue}</td><td>${x.due}</td><td>₹${x.fine}</td></tr>`;
    });
    })
    }

    function add(){
    fetch('/add',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({barcode:bc,book_id:book.value})})
    .then(()=>{alert("✅ Book Added");search();});
    }

    function ret(){
    fetch('/return',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({loan_id:loan.value})})
    .then(()=>{alert("💰 Returned & Fine Paid");search();});
    }
    </script>
    """

# ---------------- SEARCH ----------------
@app.route('/data')
def data():
    q=request.args.get('q')
    conn=connect_db()
    cur=conn.cursor()

    cur.execute("SELECT * FROM members WHERE barcode=?",(q.upper(),))
    m=cur.fetchone()

    if not m:
        cur.execute("SELECT * FROM members WHERE name LIKE ?",("%"+q+"%",))
        m=cur.fetchone()

    if not m: return jsonify([])

    cur.execute("""
    SELECT l.id,b.title,l.issue_date,l.due_date
    FROM loans l JOIN books b ON l.book_id=b.id
    WHERE l.member_barcode=? AND l.returned=0
    """,(m[2],))

    res=[]
    for r in cur.fetchall():
        res.append({
        "id":r[0],
        "title":r[1],
        "issue":r[2],
        "due":r[3],
        "fine":fine(r[3]),
        "name":m[1],
        "barcode":m[2],
        "roll":m[3],
        "dept":m[4],
        "year":m[5],
        "sem":m[6],
        "dob":m[7]
        })
    return jsonify(res)

# ---------------- ADD ----------------
@app.route('/add',methods=['POST'])
def add():
    d=request.json
    conn=connect_db()
    cur=conn.cursor()

    cur.execute("INSERT INTO loans(member_barcode,book_id,issue_date,due_date) VALUES (?,?,?,?)",
    (d['barcode'],d['book_id'],datetime.now().date(),datetime.now().date()+timedelta(days=7)))

    conn.commit()
    return "ok"

# ---------------- RETURN ----------------
@app.route('/return',methods=['POST'])
def ret():
    d=request.json
    conn=connect_db()
    cur=conn.cursor()

    cur.execute("UPDATE loans SET returned=1 WHERE id=?",(d['loan_id'],))
    conn.commit()
    return "ok"

# ---------------- RUN ----------------
if __name__ == '__main__':
    init_db()
    app.run(debug=True)