from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
import os
import sqlite3
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
from resume_parser import parse_resume
from embeddings import get_embedding
from ranking import rank_candidates
from models import init_db

# ─────────────────────────────────────────────
#  App Configuration
# ─────────────────────────────────────────────
app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "ai_hr_secret_key_2024")

UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), "uploads")
ALLOWED_EXTENSIONS = {"pdf", "doc", "docx", "jpg", "jpeg", "png"}

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16 MB max upload

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# ─────────────────────────────────────────────
#  Helper Functions
# ─────────────────────────────────────────────
def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def get_db():
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row
    return conn


def login_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            flash("Please login to access this page.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


# ─────────────────────────────────────────────
#  Authentication Routes
# ─────────────────────────────────────────────
@app.route("/", methods=["GET"])
def index():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return render_template("index.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email    = request.form.get("email", "").strip()
        password = request.form.get("password", "").strip()

        if not email or not password:
            flash("Email and password are required.", "danger")
            return render_template("login.html")

        conn = get_db()
        user = conn.execute(
            "SELECT * FROM users WHERE email = ?", (email,)
        ).fetchone()
        conn.close()

        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            flash(f"Welcome back, {user['username']}!", "success")
            return redirect(url_for("dashboard"))
        else:
            flash("Invalid email or password.", "danger")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("login"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email    = request.form.get("email", "").strip()
        password = request.form.get("password", "").strip()

        if not username or not email or not password:
            flash("All fields are required.", "danger")
            return render_template("login.html")

        hashed_pw = generate_password_hash(password)

        try:
            conn = get_db()
            conn.execute(
                "INSERT INTO users (username, email, password) VALUES (?, ?, ?)",
                (username, email, hashed_pw),
            )
            conn.commit()
            conn.close()
            flash("Account created! Please login.", "success")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash("Email already registered.", "danger")

    return render_template("login.html")


# ─────────────────────────────────────────────
#  Dashboard
# ─────────────────────────────────────────────
@app.route("/dashboard")
@login_required
def dashboard():
    conn = get_db()
    candidates = conn.execute(
        "SELECT * FROM candidates ORDER BY score DESC"
    ).fetchall()
    job_descriptions = conn.execute(
        "SELECT * FROM job_descriptions ORDER BY created_at DESC"
    ).fetchall()
    conn.close()
    return render_template(
        "dashboard.html",
        candidates=candidates,
        job_descriptions=job_descriptions,
        username=session.get("username"),
    )


# ─────────────────────────────────────────────
#  Resume Upload & Parsing
# ─────────────────────────────────────────────
@app.route("/upload", methods=["POST"])
@login_required
def upload_resume():
    if "resume" not in request.files:
        flash("No file selected.", "danger")
        return redirect(url_for("dashboard"))

    file = request.files["resume"]
    job_id = request.form.get("job_id")

    if file.filename == "":
        flash("No file selected.", "danger")
        return redirect(url_for("dashboard"))

    if not allowed_file(file.filename):
        flash("Invalid file type. Allowed: PDF, DOC, DOCX, JPG, PNG.", "danger")
        return redirect(url_for("dashboard"))

    filename = secure_filename(file.filename)
    filepath = os.path.join(app.config["UPLOAD_FOLDER"], filename)
    file.save(filepath)

    try:
        # Parse resume text
        resume_text = parse_resume(filepath)

        # Generate embedding
        embedding = get_embedding(resume_text)

        # Get job description embedding for scoring
        score = 0.0
        if job_id:
            conn = get_db()
            job = conn.execute(
                "SELECT * FROM job_descriptions WHERE id = ?", (job_id,)
            ).fetchone()
            conn.close()
            if job:
                job_embedding = get_embedding(job["description"])
                score = rank_candidates(embedding, job_embedding)

        # Save candidate to DB
        conn = get_db()
        conn.execute(
            """INSERT INTO candidates (name, filename, resume_text, embedding, score, job_id)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (
                filename.rsplit(".", 1)[0],
                filename,
                resume_text,
                str(embedding),
                round(score * 100, 2),
                job_id,
            ),
        )
        conn.commit()
        conn.close()

        flash(f"Resume '{filename}' uploaded and parsed successfully! Score: {round(score*100, 2)}%", "success")

    except Exception as e:
        flash(f"Error processing resume: {str(e)}", "danger")

    return redirect(url_for("dashboard"))


# ─────────────────────────────────────────────
#  Job Description Routes
# ─────────────────────────────────────────────
@app.route("/add_job", methods=["POST"])
@login_required
def add_job():
    title       = request.form.get("title", "").strip()
    description = request.form.get("description", "").strip()

    if not title or not description:
        flash("Job title and description are required.", "danger")
        return redirect(url_for("dashboard"))

    conn = get_db()
    conn.execute(
        "INSERT INTO job_descriptions (title, description) VALUES (?, ?)",
        (title, description),
    )
    conn.commit()
    conn.close()

    flash(f"Job '{title}' added successfully!", "success")
    return redirect(url_for("dashboard"))


@app.route("/delete_job/<int:job_id>", methods=["POST"])
@login_required
def delete_job(job_id):
    conn = get_db()
    conn.execute("DELETE FROM job_descriptions WHERE id = ?", (job_id,))
    conn.commit()
    conn.close()
    flash("Job description deleted.", "info")
    return redirect(url_for("dashboard"))


# ─────────────────────────────────────────────
#  Candidate Routes
# ─────────────────────────────────────────────
@app.route("/candidate/<int:candidate_id>")
@login_required
def candidate_detail(candidate_id):
    conn = get_db()
    candidate = conn.execute(
        "SELECT * FROM candidates WHERE id = ?", (candidate_id,)
    ).fetchone()
    conn.close()

    if not candidate:
        flash("Candidate not found.", "danger")
        return redirect(url_for("dashboard"))

    return render_template("dashboard.html", candidate=candidate, username=session.get("username"))


@app.route("/delete_candidate/<int:candidate_id>", methods=["POST"])
@login_required
def delete_candidate(candidate_id):
    conn = get_db()
    candidate = conn.execute(
        "SELECT filename FROM candidates WHERE id = ?", (candidate_id,)
    ).fetchone()

    if candidate:
        filepath = os.path.join(app.config["UPLOAD_FOLDER"], candidate["filename"])
        if os.path.exists(filepath):
            os.remove(filepath)
        conn.execute("DELETE FROM candidates WHERE id = ?", (candidate_id,))
        conn.commit()

    conn.close()
    flash("Candidate deleted.", "info")
    return redirect(url_for("dashboard"))


# ─────────────────────────────────────────────
#  API - Ranked Candidates (JSON)
# ─────────────────────────────────────────────
@app.route("/api/ranked_candidates/<int:job_id>")
@login_required
def ranked_candidates(job_id):
    conn = get_db()
    candidates = conn.execute(
        "SELECT id, name, filename, score FROM candidates WHERE job_id = ? ORDER BY score DESC",
        (job_id,),
    ).fetchall()
    conn.close()

    result = [dict(c) for c in candidates]
    return jsonify(result)


# ─────────────────────────────────────────────
#  App Entry Point
# ─────────────────────────────────────────────
if __name__ == "__main__":
    init_db()  # Initialize database tables on startup
    app.run(debug=True, host="0.0.0.0", port=5000)