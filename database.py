import sqlite3
import os
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, 'workout.db')

def get_connection():
    # returns a connection object to the database
    return sqlite3.connect(DATABASE)
def init_db():
    # reads schema.sql and executes it
    with open(os.path.join(BASE_DIR, 'schema.sql'), 'r') as f:
        script = f.read()
    connection = get_connection()
    connection.executescript(script)
    connection.commit()
    connection.close()
def log_workout(session_date, exercise, sets, reps, weight):
    # inserts workout session data into tables
    c = get_connection()
    cursor = c.cursor()
    cursor.execute("INSERT INTO sessions (session_date) VALUES (?)", (session_date,))
    session_id = cursor.lastrowid
    cursor.execute("INSERT INTO exercises (session_id, exercise, sets, reps, weight) VALUES (?, ?, ?, ?, ?)",
    (session_id, exercise, sets, reps, weight))
    c.commit()
    c.close()
def get_sessions():
    c = get_connection()
    cursor = c.cursor()
    cursor.execute("SELECT * FROM sessions")
    results = cursor.fetchall()
    c.close()
    return results
def get_exercises_by_session(session_id):
    c = get_connection()
    cursor = c.cursor()
    cursor.execute("SELECT * FROM exercises WHERE session_id = ?", (session_id,))
    results = cursor.fetchall()
    c.close()
    return results
def get_all_workouts():
    c = get_connection()
    cursor = c.cursor()
    cursor.execute("SELECT sessions.session_date, exercises.exercise, exercises.sets, exercises.reps, exercises.weight FROM sessions JOIN exercises ON sessions.id = exercises.session_id")
    results = cursor.fetchall()
    c.close()
    return results