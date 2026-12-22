from flask import Flask, redirect, url_for, session, request
from config import SECRET_KEY, HOST, PORT
from database import init_db, user_exists
from routes.auth import auth_bp
from routes.dashboard import dashboard_bp
from services.monitor import start_monitor
app=Flask(__name__); app.secret_key=SECRET_KEY
app.register_blueprint(auth_bp); app.register_blueprint(dashboard_bp)
@app.before_request
def login_required():
    if request.endpoint in {'auth.setup','auth.login','static','health'} or request.endpoint is None: return
    if not user_exists(): return redirect(url_for('auth.setup'))
    if not session.get('logged_in'): return redirect(url_for('auth.login'))
@app.get('/health')
def health(): return {'status':'ok'}
@app.get('/')
def home(): return redirect(url_for('dashboard.index') if session.get('logged_in') else ('auth.login' if user_exists() else 'auth.setup'))
if __name__=='__main__':
    init_db(); start_monitor(); app.run(host=HOST,port=PORT,debug=False,threaded=True)
