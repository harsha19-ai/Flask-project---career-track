from app import app, db
from sqlalchemy import inspect

with app.app_context():
    inspector = inspect(db.engine)

    print("Job application columns:")
    for column in inspector.get_columns("job_applications"):
        print(column["name"], "| nullable:", column["nullable"])

    print("\nMigration version:")
    result = db.session.execute(
        db.text("SELECT version_num FROM alembic_version")
    ).all()

    print(result)