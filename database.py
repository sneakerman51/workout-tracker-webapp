import sqlite3
import os
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, 'workout.db')

def get_connection():
    return sqlite3.connect(DATABASE)

def init_db():
    with open(os.path.join(BASE_DIR, 'schema.sql'), 'r') as f:
        script = f.read()
    connection = get_connection()
    connection.executescript(script)
    connection.commit()
    connection.close()

def log_session(session_date, exercises):
    # exercises: list of dicts {exercise, sets, reps, weight}
    c = get_connection()
    cursor = c.cursor()
    cursor.execute("INSERT INTO sessions (session_date) VALUES (?)", (session_date,))
    session_id = cursor.lastrowid
    for ex in exercises:
        cursor.execute(
            "INSERT INTO exercises (session_id, exercise, sets, reps, weight) VALUES (?, ?, ?, ?, ?)",
            (session_id, ex['exercise'], ex['sets'], ex['reps'], ex['weight'])
        )
    c.commit()
    c.close()

def delete_exercise(exercise_id):
    c = get_connection()
    cursor = c.cursor()
    cursor.execute("DELETE FROM exercises WHERE exercise_id = ?", (exercise_id,))
    # Remove sessions that no longer have any exercises
    cursor.execute("DELETE FROM sessions WHERE id NOT IN (SELECT DISTINCT session_id FROM exercises)")
    c.commit()
    c.close()

def get_all_workouts():
    c = get_connection()
    cursor = c.cursor()
    cursor.execute("""
        SELECT sessions.id, sessions.session_date, exercises.exercise_id,
               exercises.exercise, exercises.sets, exercises.reps, exercises.weight
        FROM sessions
        JOIN exercises ON sessions.id = exercises.session_id
        ORDER BY sessions.session_date DESC, sessions.id DESC, exercises.exercise_id
    """)
    results = cursor.fetchall()
    c.close()
    return results

def get_prs():
    c = get_connection()
    cursor = c.cursor()
    cursor.execute("""
        SELECT e.exercise, e.sets, e.reps, e.weight, s.session_date
        FROM exercises e
        JOIN sessions s ON e.session_id = s.id
        WHERE e.weight = (
            SELECT MAX(e2.weight) FROM exercises e2 WHERE e2.exercise = e.exercise
        )
        GROUP BY e.exercise
        ORDER BY e.weight DESC
    """)
    results = cursor.fetchall()
    c.close()
    return results

def get_exercise_history(exercise):
    c = get_connection()
    cursor = c.cursor()
    cursor.execute("""
        SELECT s.session_date, MAX(e.weight) as max_weight
        FROM exercises e
        JOIN sessions s ON e.session_id = s.id
        WHERE e.exercise = ?
        GROUP BY s.session_date
        ORDER BY s.session_date
    """, (exercise,))
    results = cursor.fetchall()
    c.close()
    return results

def get_all_exercise_names():
    c = get_connection()
    cursor = c.cursor()
    cursor.execute("SELECT DISTINCT exercise FROM exercises ORDER BY exercise")
    results = [row[0] for row in cursor.fetchall()]
    c.close()
    return results
