
import os
import sqlite3

from flask import Flask, jsonify, render_template, request
from flask_migrate import Migrate
from flask_login import (
    LoginManager,
    login_user,
    logout_user,
    login_required,
    current_user
)
from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from models import db, User, JobApplication, Interview


# --------------------------------------------------
# APP CONFIGURATION
# --------------------------------------------------

app = Flask(__name__)

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///careertrack_orm.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY",
    "careertrack-local-development-key"
)

db.init_app(app)

migrate = Migrate(app, db)


# --------------------------------------------------
# FLASK LOGIN CONFIGURATION
# --------------------------------------------------

login_manager = LoginManager()
login_manager.init_app(app)


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


@login_manager.unauthorized_handler
def unauthorized():
    return jsonify({
        "error": "Please login first"
    }), 401


# --------------------------------------------------
# HOME ROUTES
# --------------------------------------------------

@app.route("/")
def home():
    return render_template("index.html")


@app.route("/skills")
def skills():
    return jsonify({
        "skills": ["Python", "Flask", "SQL", "HTML", "CSS", "JavaScript"]
    })


@app.route("/status")
def status():
    return jsonify({
        "status": "CareerTrack API is running"
    })


@app.route("/career-dashboard")
def career_dashboard():
    return render_template("career_dashboard.html")


# --------------------------------------------------
# RAW SQLITE DATABASE CONNECTION
# --------------------------------------------------

def get_raw_db_connection():
    connection = sqlite3.connect("careertrack.db")
    connection.row_factory = sqlite3.Row
    return connection


# --------------------------------------------------
# RAW SQLITE CRUD ROUTES
# --------------------------------------------------

@app.route("/db/applications", methods=["GET"])
def get_raw_applications():

    connection = get_raw_db_connection()

    applications = connection.execute(
        "SELECT * FROM applications"
    ).fetchall()

    connection.close()

    return jsonify([
        dict(application) for application in applications
    ]), 200


@app.route("/db/applications", methods=["POST"])
def create_raw_application():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Valid JSON required"}), 400

    company = data.get("company")
    role = data.get("role")
    status = data.get("status", "Applied")

    if not company or not role:
        return jsonify({
            "error": "Company and role are required"
        }), 400

    connection = get_raw_db_connection()

    cursor = connection.execute(
        """
        INSERT INTO applications (company, role, status)
        VALUES (?, ?, ?)
        """,
        (company, role, status)
    )

    connection.commit()

    application_id = cursor.lastrowid

    connection.close()

    return jsonify({
        "message": "Application created",
        "id": application_id
    }), 201


@app.route("/db/applications/<int:application_id>", methods=["PATCH"])
def update_raw_application(application_id):

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Valid JSON required"}), 400

    allowed_fields = ["company", "role", "status"]

    updates = {
        key: data[key]
        for key in allowed_fields
        if key in data
    }

    if not updates:
        return jsonify({
            "error": "No valid fields provided"
        }), 400

    connection = get_raw_db_connection()

    existing = connection.execute(
        "SELECT id FROM applications WHERE id = ?",
        (application_id,)
    ).fetchone()

    if existing is None:
        connection.close()
        return jsonify({"error": "Application not found"}), 404

    set_clause = ", ".join(
        f"{field} = ?" for field in updates
    )

    values = list(updates.values())
    values.append(application_id)

    connection.execute(
        f"UPDATE applications SET {set_clause} WHERE id = ?",
        values
    )

    connection.commit()
    connection.close()

    return jsonify({
        "message": "Application updated"
    }), 200


@app.route("/db/applications/<int:application_id>", methods=["DELETE"])
def delete_raw_application(application_id):

    connection = get_raw_db_connection()

    cursor = connection.execute(
        "DELETE FROM applications WHERE id = ?",
        (application_id,)
    )

    connection.commit()
    connection.close()

    if cursor.rowcount == 0:
        return jsonify({"error": "Application not found"}), 404

    return jsonify({
        "message": "Application deleted"
    }), 200


# --------------------------------------------------
# REGISTRATION
# --------------------------------------------------

@app.route("/register", methods=["POST"])
def register():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Valid JSON required"}), 400

    username = data.get("username")
    password = data.get("password")

    if not isinstance(username, str) or not isinstance(password, str):
        return jsonify({
            "error": "Username and password are required"
        }), 400

    username = username.strip()

    if not username or not password:
        return jsonify({
            "error": "Username and password cannot be empty"
        }), 400

    if len(password) < 8:
        return jsonify({
            "error": "Password must contain at least 8 characters"
        }), 400

    existing_user = db.session.execute(
        db.select(User).where(User.username == username)
    ).scalar_one_or_none()

    if existing_user:
        return jsonify({
            "error": "Username already exists"
        }), 409

    hashed_password = generate_password_hash(password)

    new_user = User(
        username=username,
        password=hashed_password
    )

    db.session.add(new_user)
    db.session.commit()

    return jsonify({
        "message": "Registration successful",
        "user_id": new_user.id,
        "username": new_user.username
    }), 201


# --------------------------------------------------
# LOGIN
# --------------------------------------------------

@app.route("/login", methods=["POST"])
def login():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Valid JSON required"}), 400

    username = data.get("username")
    password = data.get("password")

    if not isinstance(username, str) or not isinstance(password, str):
        return jsonify({
            "error": "Username and password are required"
        }), 400

    user = db.session.execute(
        db.select(User).where(User.username == username.strip())
    ).scalar_one_or_none()

    if user is None:
        return jsonify({
            "error": "Invalid username or password"
        }), 401

    if not check_password_hash(user.password, password):
        return jsonify({
            "error": "Invalid username or password"
        }), 401

    login_user(user)

    return jsonify({
        "message": "Login successful",
        "user_id": current_user.id,
        "username": current_user.username
    }), 200


# --------------------------------------------------
# PROFILE
# --------------------------------------------------

@app.route("/profile", methods=["GET"])
@login_required
def profile():

    return jsonify({
        "message": "Welcome to your profile",
        "user_id": current_user.id,
        "username": current_user.username
    }), 200


# --------------------------------------------------
# LOGOUT
# --------------------------------------------------

@app.route("/logout", methods=["POST"])
@login_required
def logout():

    logout_user()

    return jsonify({
        "message": "Logout successful"
    }), 200


# --------------------------------------------------
# ORM: CREATE JOB APPLICATION
# --------------------------------------------------

@app.route("/orm/applications", methods=["POST"])
@login_required
def create_application():

    data = request.get_json(silent=True)

    if error:
        return jsonify({"error": error}), 400

    company = data.get("company")
    role = data.get("role")
    status = data.get("status", "Applied")

    if not isinstance(company, str) or not isinstance(role, str):
        return jsonify({
            "error": "Company and role are required"
        }), 400

    company = company.strip()
    role = role.strip()

    if not company or not role:
        return jsonify({
            "error": "Company and role cannot be empty"
        }), 400

    application = JobApplication(
        company=company,
        role=role,
        status=status,
        user_id=current_user.id
    )

    db.session.add(application)
    db.session.commit()

    return jsonify({
        "message": "Application created successfully",
        "application": {
            "id": application.id,
            "company": application.company,
            "role": application.role,
            "status": application.status
        }
    }), 201


# --------------------------------------------------
# ORM: GET LOGGED-IN USER APPLICATIONS
# --------------------------------------------------

@app.route("/orm/applications", methods=["GET"])
@login_required
def get_applications():

    applications = db.session.execute(
        db.select(JobApplication)
        .where(JobApplication.user_id == current_user.id)
        .order_by(JobApplication.id.desc())
    ).scalars().all()

    return jsonify([
        {
            "id": application.id,
            "company": application.company,
            "role": application.role,
            "status": application.status
        }
        for application in applications
    ]), 200


# --------------------------------------------------
# ORM: UPDATE APPLICATION
# --------------------------------------------------

@app.route("/orm/applications/<int:application_id>", methods=["PATCH"])
@login_required
def update_application(application_id):

    application = db.session.execute(
        db.select(JobApplication).where(
            JobApplication.id == application_id,
            JobApplication.user_id == current_user.id
        )
    ).scalar_one_or_none()

    if application is None:
        return jsonify({
            "error": "Application not found"
        }), 404

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Valid JSON required"}), 400

    allowed_fields = ["company", "role", "status"]

    for field in allowed_fields:
        if field in data:
            value = data[field]

            if not isinstance(value, str) or not value.strip():
                return jsonify({
                    "error": f"{field} must be a non-empty string"
                }), 400

            setattr(application, field, value.strip())

    db.session.commit()

    return jsonify({
        "message": "Application updated successfully",
        "application": {
            "id": application.id,
            "company": application.company,
            "role": application.role,
            "status": application.status
        }
    }), 200


# --------------------------------------------------
# ORM: DELETE APPLICATION
# --------------------------------------------------

@app.route("/orm/applications/<int:application_id>", methods=["DELETE"])
@login_required
def delete_application(application_id):

    application = db.session.execute(
        db.select(JobApplication).where(
            JobApplication.id == application_id,
            JobApplication.user_id == current_user.id
        )
    ).scalar_one_or_none()

    if application is None:
        return jsonify({
            "error": "Application not found"
        }), 404

    db.session.delete(application)
    db.session.commit()

    return jsonify({
        "message": "Application deleted successfully"
    }), 200
@app.route("/api/applications", methods=["GET"])
@login_required
def api_get_applications():

    applications = db.session.execute(
        db.select(JobApplication).where(
            JobApplication.user_id == current_user.id
        )
    ).scalars().all()

    return jsonify({
        "success": True,
        "count": len(applications),
        "applications": [
            {
                "id": app.id,
                "company": app.company,
                "role": app.role,
                "status": app.status
            }
            for app in applications
        ]
    }), 200
@app.route("/api/applications", methods=["POST"])
@login_required
def api_create_application():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Valid JSON required"}), 400

    company = data.get("company")
    role = data.get("role")

    if not isinstance(company, str) or not isinstance(role, str):
        return jsonify({"error": "Company and role are required"}), 400

    company = company.strip()
    role = role.strip()

    if not company or not role:
        return jsonify({"error": "Company and role cannot be empty"}), 400

    application = JobApplication(
        company=company,
        role=role,
        status="Applied",
        user_id=current_user.id
    )

    db.session.add(application)
    db.session.commit()

    return jsonify({
        "message": "Application created",
        "id": application.id
    }), 201


@app.route("/api/applications/<int:application_id>", methods=["PATCH"])
@login_required
def api_update_application(application_id):

    application = db.session.execute(
        db.select(JobApplication).where(
            JobApplication.id == application_id,
            JobApplication.user_id == current_user.id
        )
    ).scalar_one_or_none()

    if application is None:
        return jsonify({"error": "Application not found"}), 404

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Valid JSON required"}), 400

    allowed_fields = ["company", "role", "status"]

    updates = {
        key: data[key]
        for key in allowed_fields
        if key in data
    }

    if not updates:
        return jsonify({"error": "No valid fields provided"}), 400

    for key, value in updates.items():
        if not isinstance(value, str) or not value.strip():
            return jsonify({"error": f"{key} must be a non-empty string"}), 400

        setattr(application, key, value.strip())

    db.session.commit()

    return jsonify({
        "message": "Application updated successfully"
    }), 200


@app.route("/api/applications/<int:application_id>", methods=["DELETE"])
@login_required
def api_delete_application(application_id):

    application = db.session.execute(
        db.select(JobApplication).where(
            JobApplication.id == application_id,
            JobApplication.user_id == current_user.id
        )
    ).scalar_one_or_none()

    if application is None:
        return jsonify({"error": "Application not found"}), 404

    db.session.delete(application)
    db.session.commit()

    return jsonify({
        "message": "Application deleted successfully"
    }), 200

def validate_application_data(data, partial=False):

    if not isinstance(data, dict):
        return None, "Valid JSON object required"

    allowed_fields = ["company", "role", "status"]

    if not partial:
        required_fields = ["company", "role"]

        for field in required_fields:
            if field not in data:
                return None, f"{field} is required"

    for field, value in data.items():

        if field not in allowed_fields:
            return None, f"Invalid field: {field}"

        if not isinstance(value, str) or not value.strip():
            return None, f"{field} must be a non-empty string"

    if "status" in data:
        allowed_statuses = [
            "Applied",
            "Shortlisted",
            "Interview Scheduled",
            "Selected",
            "Rejected"
        ]

        if data["status"].strip() not in allowed_statuses:
            return None, "Invalid application status"

    return data, None
# --------------------------------------------------
# RUN APPLICATION
# --------------------------------------------------

if __name__ == "__main__":
    app.run(debug=True)
