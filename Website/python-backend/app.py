import json
import os
from flask import Flask, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash
from db import get_connection, init_db

app = Flask(__name__, static_folder='static', template_folder='templates')
app.secret_key = os.getenv('SECRET_KEY', 'dev_secret_please_change')

init_db()


def query_db(query, args=(), one=False):
    conn = get_connection()
    cur = conn.execute(query, args)
    rows = cur.fetchall()
    conn.close()
    return (rows[0] if rows else None) if one else rows


def execute_db(query, args=()):
    conn = get_connection()
    cur = conn.execute(query, args)
    conn.commit()
    lastrowid = cur.lastrowid
    conn.close()
    return lastrowid


def get_current_user():
    user_id = session.get('user_id')
    if not user_id:
        return None
    row = query_db('SELECT * FROM users WHERE id = ?', (user_id,), one=True)
    return row


@app.before_request
def load_user():
    g.user = get_current_user()


def login_required(view):
    def wrapped_view(**kwargs):
        if g.user is None:
            return redirect(url_for('login'))
        return view(**kwargs)
    wrapped_view.__name__ = view.__name__
    return wrapped_view


def admin_required(view):
    def wrapped_view(**kwargs):
        if g.user is None or g.user['role'] != 'admin':
            return redirect(url_for('login'))
        return view(**kwargs)
    wrapped_view.__name__ = view.__name__
    return wrapped_view


@app.route('/')
@login_required
def dashboard():
    active_match = query_db('SELECT * FROM matches WHERE status = ? ORDER BY created_at DESC LIMIT 1', ('open',), one=True)
    my_bets = query_db(
        'SELECT bets.*, matches.title FROM bets JOIN matches ON bets.match_id = matches.id WHERE bets.user_id = ? ORDER BY bets.created_at DESC',
        (g.user['id'],)
    )
    total_bet_amount = sum(bet['amount'] for bet in my_bets)
    active_bet_amount = 0
    if active_match:
        active_bet = query_db('SELECT amount FROM bets WHERE user_id = ? AND match_id = ?', (g.user['id'], active_match['id']), one=True)
        if active_bet:
            active_bet_amount = active_bet['amount']
        match_details = query_db('SELECT * FROM bets WHERE match_id = ?', (active_match['id'],))
    else:
        match_details = None
    return render_template(
        'dashboard.html',
        user=g.user,
        active_match=active_match,
        my_bets=my_bets,
        match_details=match_details,
        total_bet_amount=total_bet_amount,
        active_bet_amount=active_bet_amount
    )


@app.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        email = request.form['email'].strip().lower()
        password = request.form['password']
        user = query_db('SELECT * FROM users WHERE email = ?', (email,), one=True)
        if user is None or not check_password_hash(user['password_hash'], password):
            error = 'Invalid email or password'
        else:
            session.clear()
            session['user_id'] = user['id']
            return redirect(url_for('dashboard'))
    return render_template('login.html', error=error)


@app.route('/register', methods=['GET', 'POST'])
def register():
    error = None
    if request.method == 'POST':
        username = request.form['username'].strip()
        email = request.form['email'].strip().lower()
        password = request.form['password']

        if not username or not email or not password:
            error = 'All fields are required.'
        elif query_db('SELECT id FROM users WHERE username = ? OR email = ?', (username, email), one=True):
            error = 'Username or email already exists.'
        else:
            password_hash = generate_password_hash(password)
            execute_db('INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)', (username, email, password_hash))
            user = query_db('SELECT * FROM users WHERE email = ?', (email,), one=True)
            session.clear()
            session['user_id'] = user['id']
            return redirect(url_for('dashboard'))
    return render_template('register.html', error=error)


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


@app.route('/place-bet', methods=['POST'])
@login_required
def place_bet():
    match_id = request.form.get('match_id')
    digits = request.form.getlist('digits')
    if not match_id or not digits:
        return redirect(url_for('dashboard'))

    digits = [int(d) for d in digits if d.isdigit()]
    digits = sorted(set(digits))
    if len(digits) == 0 or len(digits) > 3:
        return redirect(url_for('dashboard'))

    match = query_db('SELECT * FROM matches WHERE id = ? AND status = ?', (match_id, 'open'), one=True)
    if not match:
        return redirect(url_for('dashboard'))

    if query_db('SELECT * FROM bets WHERE user_id = ? AND match_id = ?', (g.user['id'], match_id), one=True):
        return redirect(url_for('dashboard'))

    total_cost = len(digits) * match['entry_fee']
    if g.user['wallet'] < total_cost:
        return redirect(url_for('dashboard'))

    new_balance = g.user['wallet'] - total_cost
    execute_db('UPDATE users SET wallet = ? WHERE id = ?', (new_balance, g.user['id']))
    execute_db(
        'INSERT INTO bets (user_id, match_id, digits, amount) VALUES (?, ?, ?, ?)',
        (g.user['id'], match_id, json.dumps(digits), total_cost)
    )
    execute_db(
        'INSERT INTO transactions (user_id, type, amount, balance_after, description) VALUES (?, ?, ?, ?, ?)',
        (g.user['id'], 'debit', total_cost, new_balance, f'Bet placed for {match["title"]}')
    )
    return redirect(url_for('dashboard'))


@app.route('/history')
@login_required
def history():
    matches = query_db('SELECT * FROM matches WHERE status IN (?, ?) ORDER BY created_at DESC', ('closed', 'result'))
    return render_template('history.html', user=g.user, matches=matches)


@app.route('/leaderboard')
@login_required
def leaderboard():
    leaders = query_db('SELECT username, wallet FROM users ORDER BY wallet DESC LIMIT 10')
    return render_template('leaderboard.html', user=g.user, leaders=leaders)


@app.route('/admin', methods=['GET', 'POST'])
@admin_required
def admin_panel():
    message = None
    error = None
    if request.method == 'POST' and 'title' in request.form:
        title = request.form['title'].strip()
        description = request.form['description'].strip()
        entry_fee = int(request.form['entry_fee'] or 10)
        prize_amount = int(request.form['prize_amount'] or 30)
        if not title:
            error = 'Title is required.'
        else:
            execute_db(
                'INSERT INTO matches (title, description, entry_fee, prize_amount) VALUES (?, ?, ?, ?)',
                (title, description, entry_fee, prize_amount)
            )
            message = 'Match created successfully.'

    matches = query_db('SELECT * FROM matches ORDER BY created_at DESC')
    overview = {
        'total_users': query_db('SELECT COUNT(*) as count FROM users', one=True)['count'],
        'open_matches': query_db('SELECT COUNT(*) as count FROM matches WHERE status = ?', ('open',), one=True)['count'],
        'total_bets': query_db('SELECT COUNT(*) as count FROM bets', one=True)['count'],
        'total_transactions': query_db('SELECT COUNT(*) as count FROM transactions', one=True)['count']
    }
    return render_template('admin.html', user=g.user, matches=matches, overview=overview, message=message, error=error)


@app.route('/admin/result', methods=['POST'])
@admin_required
def admin_result():
    match_id = request.form.get('match_id')
    score_value = request.form.get('score')
    if not match_id or not score_value.isdigit():
        return redirect(url_for('admin_panel'))

    match = query_db('SELECT * FROM matches WHERE id = ?', (match_id,), one=True)
    if not match:
        return redirect(url_for('admin_panel'))

    score = int(score_value)
    result_digit = score % 10
    execute_db('UPDATE matches SET result_score = ?, result_digit = ?, status = ? WHERE id = ?',
               (score, result_digit, 'result', match_id))

    bets = query_db('SELECT * FROM bets WHERE match_id = ?', (match_id,))
    for bet in bets:
        digits = json.loads(bet['digits'])
        if result_digit in digits:
            execute_db('UPDATE bets SET status = ? WHERE id = ?', ('won', bet['id']))
            new_balance = query_db('SELECT wallet FROM users WHERE id = ?', (bet['user_id'],), one=True)['wallet'] + match['prize_amount']
            execute_db('UPDATE users SET wallet = ? WHERE id = ?', (new_balance, bet['user_id']))
            execute_db('INSERT INTO transactions (user_id, type, amount, balance_after, description) VALUES (?, ?, ?, ?, ?)',
                       (bet['user_id'], 'credit', match['prize_amount'], new_balance, f'Winnings for {match["title"]}'))
        else:
            execute_db('UPDATE bets SET status = ? WHERE id = ?', ('lost', bet['id']))
    return redirect(url_for('admin_panel'))


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8000, debug=True)
