from app import app, db
import os

with app.app_context():
    db.create_all()
    print("Database created.")
    print("Database path:", os.path.abspath("instance/library.db"))
