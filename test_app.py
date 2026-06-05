import os
import sqlite3
import tempfile
import unittest
from urllib.parse import urlencode

import database
import app as flask_app


def _seed(exercises_list, date='2026-01-01'):
    database.log_session(date, exercises_list)


class TestDatabase(unittest.TestCase):

    def setUp(self):
        self.db_fd, self.db_path = tempfile.mkstemp(suffix='.db')
        self._orig = database.DATABASE
        database.DATABASE = self.db_path
        database.init_db()

    def tearDown(self):
        database.DATABASE = self._orig
        os.close(self.db_fd)
        os.unlink(self.db_path)

    # --- init_db ---

    def test_init_db_creates_tables(self):
        conn = sqlite3.connect(self.db_path)
        tables = {r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        )}
        conn.close()
        self.assertIn('sessions', tables)
        self.assertIn('exercises', tables)

    def test_init_db_idempotent(self):
        database.init_db()  # calling twice should not raise
        conn = sqlite3.connect(self.db_path)
        count = conn.execute("SELECT COUNT(*) FROM sessions").fetchone()[0]
        conn.close()
        self.assertEqual(count, 0)

    # --- log_session ---

    def test_log_session_single_exercise(self):
        _seed([{'exercise': 'Bench Press', 'sets': 4, 'reps': 8, 'weight': 185.0}])
        rows = database.get_all_workouts()
        self.assertEqual(len(rows), 1)
        _, date, _, exercise, sets, reps, weight = rows[0]
        self.assertEqual(date, '2026-01-01')
        self.assertEqual(exercise, 'Bench Press')
        self.assertEqual(sets, 4)
        self.assertEqual(reps, 8)
        self.assertEqual(weight, 185.0)

    def test_log_session_multiple_exercises_share_session(self):
        _seed([
            {'exercise': 'Bench Press', 'sets': 4, 'reps': 8, 'weight': 185.0},
            {'exercise': 'Squat',       'sets': 3, 'reps': 5, 'weight': 225.0},
        ])
        rows = database.get_all_workouts()
        self.assertEqual(len(rows), 2)
        session_ids = {row[0] for row in rows}
        self.assertEqual(len(session_ids), 1, "both exercises should share one session")

    def test_log_session_two_sessions_different_ids(self):
        _seed([{'exercise': 'Bench Press', 'sets': 4, 'reps': 8, 'weight': 185.0}], date='2026-01-01')
        _seed([{'exercise': 'Deadlift',   'sets': 3, 'reps': 3, 'weight': 315.0}], date='2026-01-08')
        rows = database.get_all_workouts()
        session_ids = {row[0] for row in rows}
        self.assertEqual(len(session_ids), 2)

    # --- delete_exercise ---

    def test_delete_exercise_removes_one_row(self):
        _seed([
            {'exercise': 'Bench Press', 'sets': 4, 'reps': 8, 'weight': 185.0},
            {'exercise': 'Squat',       'sets': 3, 'reps': 5, 'weight': 225.0},
        ])
        rows = database.get_all_workouts()
        target_id = rows[0][2]
        database.delete_exercise(target_id)
        after = database.get_all_workouts()
        self.assertEqual(len(after), 1)
        self.assertNotEqual(after[0][2], target_id)

    def test_delete_last_exercise_removes_orphan_session(self):
        _seed([{'exercise': 'Bench Press', 'sets': 4, 'reps': 8, 'weight': 185.0}])
        exercise_id = database.get_all_workouts()[0][2]
        database.delete_exercise(exercise_id)
        conn = sqlite3.connect(self.db_path)
        count = conn.execute("SELECT COUNT(*) FROM sessions").fetchone()[0]
        conn.close()
        self.assertEqual(count, 0)

    def test_delete_one_of_two_exercises_keeps_session(self):
        _seed([
            {'exercise': 'Bench Press', 'sets': 4, 'reps': 8, 'weight': 185.0},
            {'exercise': 'Squat',       'sets': 3, 'reps': 5, 'weight': 225.0},
        ])
        rows = database.get_all_workouts()
        database.delete_exercise(rows[0][2])
        conn = sqlite3.connect(self.db_path)
        count = conn.execute("SELECT COUNT(*) FROM sessions").fetchone()[0]
        conn.close()
        self.assertEqual(count, 1, "session should persist while it still has exercises")

    # --- get_all_workouts ---

    def test_get_all_workouts_empty(self):
        self.assertEqual(database.get_all_workouts(), [])

    def test_get_all_workouts_ordered_newest_first(self):
        _seed([{'exercise': 'Squat',       'sets': 3, 'reps': 5, 'weight': 225.0}], date='2026-01-01')
        _seed([{'exercise': 'Bench Press', 'sets': 4, 'reps': 8, 'weight': 185.0}], date='2026-02-01')
        rows = database.get_all_workouts()
        self.assertEqual(rows[0][1], '2026-02-01')
        self.assertEqual(rows[1][1], '2026-01-01')

    # --- get_prs ---

    def test_get_prs_empty(self):
        self.assertEqual(database.get_prs(), [])

    def test_get_prs_returns_max_weight(self):
        _seed([{'exercise': 'Bench Press', 'sets': 4, 'reps': 8, 'weight': 185.0}], date='2026-01-01')
        _seed([{'exercise': 'Bench Press', 'sets': 4, 'reps': 8, 'weight': 205.0}], date='2026-01-08')
        prs = database.get_prs()
        self.assertEqual(len(prs), 1)
        self.assertEqual(prs[0][0], 'Bench Press')
        self.assertEqual(prs[0][3], 205.0)

    def test_get_prs_ranked_heaviest_first(self):
        _seed([
            {'exercise': 'Bench Press', 'sets': 4, 'reps': 8, 'weight': 185.0},
            {'exercise': 'Deadlift',    'sets': 3, 'reps': 3, 'weight': 315.0},
        ])
        prs = database.get_prs()
        self.assertEqual(prs[0][0], 'Deadlift')
        self.assertEqual(prs[1][0], 'Bench Press')

    def test_get_prs_one_entry_per_exercise(self):
        _seed([{'exercise': 'Bench Press', 'sets': 4, 'reps': 8, 'weight': 185.0}], '2026-01-01')
        _seed([{'exercise': 'Bench Press', 'sets': 4, 'reps': 8, 'weight': 205.0}], '2026-01-08')
        _seed([{'exercise': 'Bench Press', 'sets': 4, 'reps': 8, 'weight': 195.0}], '2026-01-15')
        prs = database.get_prs()
        self.assertEqual(len(prs), 1)

    # --- get_exercise_history ---

    def test_get_exercise_history_empty(self):
        self.assertEqual(database.get_exercise_history('Ghost Exercise'), [])

    def test_get_exercise_history_ordered_chronologically(self):
        _seed([{'exercise': 'Squat', 'sets': 3, 'reps': 5, 'weight': 200.0}], '2026-01-01')
        _seed([{'exercise': 'Squat', 'sets': 3, 'reps': 5, 'weight': 225.0}], '2026-02-01')
        history = database.get_exercise_history('Squat')
        self.assertEqual(len(history), 2)
        self.assertEqual(history[0], ('2026-01-01', 200.0))
        self.assertEqual(history[1], ('2026-02-01', 225.0))

    def test_get_exercise_history_max_weight_per_session(self):
        # Two Squat entries in same session — should return only the max
        _seed([
            {'exercise': 'Squat', 'sets': 3, 'reps': 5, 'weight': 185.0},
            {'exercise': 'Squat', 'sets': 3, 'reps': 5, 'weight': 225.0},
        ], '2026-01-01')
        history = database.get_exercise_history('Squat')
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0][1], 225.0)

    def test_get_exercise_history_ignores_other_exercises(self):
        _seed([
            {'exercise': 'Bench Press', 'sets': 4, 'reps': 8, 'weight': 185.0},
            {'exercise': 'Squat',       'sets': 3, 'reps': 5, 'weight': 225.0},
        ])
        history = database.get_exercise_history('Bench Press')
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0][1], 185.0)

    # --- get_all_exercise_names ---

    def test_get_all_exercise_names_empty(self):
        self.assertEqual(database.get_all_exercise_names(), [])

    def test_get_all_exercise_names_distinct_sorted(self):
        _seed([
            {'exercise': 'Squat',       'sets': 3, 'reps': 5, 'weight': 225.0},
            {'exercise': 'Bench Press', 'sets': 4, 'reps': 8, 'weight': 185.0},
        ])
        _seed([{'exercise': 'Squat', 'sets': 3, 'reps': 5, 'weight': 235.0}], '2026-02-01')
        names = database.get_all_exercise_names()
        self.assertEqual(names, sorted(names))
        self.assertEqual(len(names), 2)
        self.assertIn('Bench Press', names)
        self.assertIn('Squat', names)


class TestRoutes(unittest.TestCase):

    def setUp(self):
        self.db_fd, self.db_path = tempfile.mkstemp(suffix='.db')
        self._orig = database.DATABASE
        database.DATABASE = self.db_path
        database.init_db()
        flask_app.app.config['TESTING'] = True
        self.client = flask_app.app.test_client()

    def tearDown(self):
        database.DATABASE = self._orig
        os.close(self.db_fd)
        os.unlink(self.db_path)

    # --- home ---

    def test_home_200(self):
        r = self.client.get('/')
        self.assertEqual(r.status_code, 200)
        self.assertIn(b'WorkoutTracker', r.data)

    # --- /log GET ---

    def test_log_get_200(self):
        r = self.client.get('/log')
        self.assertEqual(r.status_code, 200)
        self.assertIn(b'Log a Session', r.data)

    def test_log_get_includes_existing_exercise_names(self):
        database.log_session('2026-01-01', [
            {'exercise': 'Deadlift', 'sets': 3, 'reps': 3, 'weight': 315.0}
        ])
        r = self.client.get('/log')
        self.assertIn(b'Deadlift', r.data)

    # --- /log POST ---

    def test_log_post_redirects(self):
        r = self.client.post('/log', data={
            'session_date': '2026-01-01',
            'exercise[]': 'Bench Press',
            'sets[]': '4',
            'reps[]': '8',
            'weight[]': '185',
        })
        self.assertEqual(r.status_code, 302)
        self.assertIn('/sessions', r.headers['Location'])

    def test_log_post_single_exercise_saved(self):
        self.client.post('/log', data={
            'session_date': '2026-01-01',
            'exercise[]': 'Bench Press',
            'sets[]': '4',
            'reps[]': '8',
            'weight[]': '185',
        })
        rows = database.get_all_workouts()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][3], 'Bench Press')

    def _post_multi(self, pairs):
        body = urlencode(pairs)
        return self.client.post(
            '/log', data=body,
            content_type='application/x-www-form-urlencoded'
        )

    def test_log_post_multiple_exercises_one_session(self):
        self._post_multi([
            ('session_date', '2026-01-01'),
            ('exercise[]', 'Bench Press'),
            ('exercise[]', 'Squat'),
            ('sets[]',     '4'),
            ('sets[]',     '3'),
            ('reps[]',     '8'),
            ('reps[]',     '5'),
            ('weight[]',   '185'),
            ('weight[]',   '225'),
        ])
        rows = database.get_all_workouts()
        self.assertEqual(len(rows), 2)
        self.assertEqual(len({row[0] for row in rows}), 1)

    def test_log_post_skips_blank_exercise_name(self):
        self._post_multi([
            ('session_date', '2026-01-01'),
            ('exercise[]', 'Bench Press'),
            ('exercise[]', '   '),
            ('sets[]',    '4'),
            ('sets[]',    '3'),
            ('reps[]',    '8'),
            ('reps[]',    '5'),
            ('weight[]',  '185'),
            ('weight[]',  '0'),
        ])
        rows = database.get_all_workouts()
        self.assertEqual(len(rows), 1)

    def test_log_post_no_valid_exercises_skips_insert(self):
        self.client.post('/log', data={
            'session_date': '2026-01-01',
            'exercise[]': '  ',
            'sets[]': '3',
            'reps[]': '5',
            'weight[]': '0',
        })
        self.assertEqual(database.get_all_workouts(), [])

    # --- /sessions ---

    def test_sessions_empty_state(self):
        r = self.client.get('/sessions')
        self.assertEqual(r.status_code, 200)
        self.assertIn(b'No workouts yet', r.data)

    def test_sessions_shows_exercises(self):
        database.log_session('2026-01-01', [
            {'exercise': 'Bench Press', 'sets': 4, 'reps': 8, 'weight': 185.0},
        ])
        r = self.client.get('/sessions')
        self.assertIn(b'Bench Press', r.data)
        self.assertIn(b'185', r.data)

    def test_sessions_groups_multiple_exercises(self):
        database.log_session('2026-01-01', [
            {'exercise': 'Bench Press', 'sets': 4, 'reps': 8, 'weight': 185.0},
            {'exercise': 'Squat',       'sets': 3, 'reps': 5, 'weight': 225.0},
        ])
        r = self.client.get('/sessions')
        self.assertIn(b'Bench Press', r.data)
        self.assertIn(b'Squat', r.data)
        # Both should appear under one date header (one session-card)
        self.assertEqual(r.data.count(b'2026-01-01'), 1)

    # --- /delete_exercise ---

    def test_delete_exercise_redirects(self):
        database.log_session('2026-01-01', [
            {'exercise': 'Bench Press', 'sets': 4, 'reps': 8, 'weight': 185.0},
        ])
        eid = database.get_all_workouts()[0][2]
        r = self.client.post(f'/delete_exercise/{eid}')
        self.assertEqual(r.status_code, 302)

    def test_delete_exercise_removes_record(self):
        database.log_session('2026-01-01', [
            {'exercise': 'Bench Press', 'sets': 4, 'reps': 8, 'weight': 185.0},
            {'exercise': 'Squat',       'sets': 3, 'reps': 5, 'weight': 225.0},
        ])
        rows = database.get_all_workouts()
        eid = rows[0][2]
        self.client.post(f'/delete_exercise/{eid}')
        after = database.get_all_workouts()
        self.assertEqual(len(after), 1)
        self.assertNotEqual(after[0][2], eid)

    def test_delete_last_exercise_cleans_session(self):
        database.log_session('2026-01-01', [
            {'exercise': 'Bench Press', 'sets': 4, 'reps': 8, 'weight': 185.0},
        ])
        eid = database.get_all_workouts()[0][2]
        self.client.post(f'/delete_exercise/{eid}')
        self.assertEqual(database.get_all_workouts(), [])

    # --- /prs ---

    def test_prs_empty_state(self):
        r = self.client.get('/prs')
        self.assertEqual(r.status_code, 200)
        self.assertIn(b'No records yet', r.data)

    def test_prs_shows_max_weight(self):
        database.log_session('2026-01-01', [
            {'exercise': 'Deadlift', 'sets': 3, 'reps': 3, 'weight': 315.0},
        ])
        database.log_session('2026-01-08', [
            {'exercise': 'Deadlift', 'sets': 3, 'reps': 3, 'weight': 335.0},
        ])
        r = self.client.get('/prs')
        self.assertIn(b'Deadlift', r.data)
        self.assertIn(b'335', r.data)
        self.assertNotIn(b'315.0', r.data)  # old PR should not appear as the weight

    def test_prs_ranked_heaviest_first(self):
        database.log_session('2026-01-01', [
            {'exercise': 'Bench Press', 'sets': 4, 'reps': 8, 'weight': 185.0},
            {'exercise': 'Deadlift',    'sets': 3, 'reps': 3, 'weight': 315.0},
        ])
        r = self.client.get('/prs')
        bench_pos = r.data.find(b'Bench Press')
        dead_pos = r.data.find(b'Deadlift')
        self.assertLess(dead_pos, bench_pos, "Deadlift (heavier) should appear first")

    # --- /progress ---

    def test_progress_no_selection_200(self):
        r = self.client.get('/progress')
        self.assertEqual(r.status_code, 200)

    def test_progress_empty_no_exercises(self):
        r = self.client.get('/progress')
        self.assertIn(b'No exercises yet', r.data)

    def test_progress_with_exercise_shows_chart_data(self):
        database.log_session('2026-01-01', [
            {'exercise': 'Squat', 'sets': 3, 'reps': 5, 'weight': 225.0},
        ])
        r = self.client.get('/progress?exercise=Squat')
        self.assertEqual(r.status_code, 200)
        self.assertIn(b'225', r.data)
        self.assertIn(b'2026-01-01', r.data)

    def test_progress_unknown_exercise_no_crash(self):
        database.log_session('2026-01-01', [
            {'exercise': 'Squat', 'sets': 3, 'reps': 5, 'weight': 225.0},
        ])
        r = self.client.get('/progress?exercise=NonExistent')
        self.assertEqual(r.status_code, 200)

    def test_progress_dropdown_contains_exercise_names(self):
        database.log_session('2026-01-01', [
            {'exercise': 'Bench Press', 'sets': 4, 'reps': 8, 'weight': 185.0},
        ])
        r = self.client.get('/progress')
        self.assertIn(b'Bench Press', r.data)


if __name__ == '__main__':
    unittest.main(verbosity=2)
