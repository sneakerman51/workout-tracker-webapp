from flask import Flask, render_template, request, redirect
from database import log_workout, get_all_workouts, init_db
app = Flask(__name__)

with app.app_context():
    init_db()
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/log', methods=['GET', 'POST'])
def log():
    if request.method == 'POST':
    # run log_workout
        rf = request.form
        log_workout(rf['session_date'], rf['exercise'], rf['sets'], rf['reps'], rf['weight'])
        return redirect('/sessions')
    else:
    # show the form
        return render_template('log.html')
@app.route('/sessions')
def past_sessions():
    data = get_all_workouts()
    return render_template('past_sessions.html', sessions=data)

if __name__ == '__main__':
    app.run(debug=True)