from collections import OrderedDict
from flask import Flask, render_template, request, redirect
from database import (
    log_session, delete_exercise, get_all_workouts,
    get_prs, get_exercise_history, get_all_exercise_names, init_db
)

app = Flask(__name__)

with app.app_context():
    init_db()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/log', methods=['GET', 'POST'])
def log():
    if request.method == 'POST':
        session_date = request.form['session_date']
        exercise_names = request.form.getlist('exercise[]')
        sets_list = request.form.getlist('sets[]')
        reps_list = request.form.getlist('reps[]')
        weights_list = request.form.getlist('weight[]')
        exercises = [
            {'exercise': e.strip(), 'sets': s, 'reps': r, 'weight': w}
            for e, s, r, w in zip(exercise_names, sets_list, reps_list, weights_list)
            if e.strip()
        ]
        if exercises:
            log_session(session_date, exercises)
        return redirect('/sessions')
    else:
        exercise_names = get_all_exercise_names()
        return render_template('log.html', exercise_names=exercise_names)

@app.route('/delete_exercise/<int:exercise_id>', methods=['POST'])
def remove_exercise(exercise_id):
    delete_exercise(exercise_id)
    return redirect('/sessions')

@app.route('/sessions')
def past_sessions():
    rows = get_all_workouts()
    sessions = OrderedDict()
    for session_id, session_date, exercise_id, exercise, sets, reps, weight in rows:
        if session_id not in sessions:
            sessions[session_id] = {'date': session_date, 'exercises': []}
        sessions[session_id]['exercises'].append({
            'exercise_id': exercise_id,
            'exercise': exercise,
            'sets': sets,
            'reps': reps,
            'weight': weight
        })
    return render_template('past_sessions.html', sessions=list(sessions.values()))

@app.route('/prs')
def personal_records():
    prs = get_prs()
    return render_template('prs.html', prs=prs)

@app.route('/progress')
def progress():
    selected = request.args.get('exercise', '')
    exercises = get_all_exercise_names()
    history = get_exercise_history(selected) if selected else []
    dates = [row[0] for row in history]
    weights = [row[1] for row in history]
    return render_template('progress.html', exercises=exercises, selected=selected, dates=dates, weights=weights)

if __name__ == '__main__':
    app.run(debug=True)
