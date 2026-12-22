from datetime import datetime,timezone
from flask import Blueprint,render_template,request,redirect,url_for,flash,session
from werkzeug.security import generate_password_hash,check_password_hash
from database import user_exists,create_user,get_user
auth_bp=Blueprint('auth',__name__)
@auth_bp.route('/setup',methods=['GET','POST'])
def setup():
    if user_exists():return redirect(url_for('auth.login'))
    if request.method=='POST':
        u=request.form.get('username','').strip(); p=request.form.get('password','')
        if len(u)<3 or len(p)<8:flash('Username must be 3+ characters and password 8+ characters.','error')
        elif p!=request.form.get('confirm_password'):flash('Passwords do not match.','error')
        else:
            create_user(u,generate_password_hash(p),datetime.now(timezone.utc).isoformat()); session['logged_in']=True; session['username']=u; return redirect(url_for('dashboard.index'))
    return render_template('setup.html')
@auth_bp.route('/login',methods=['GET','POST'])
def login():
    if not user_exists():return redirect(url_for('auth.setup'))
    if request.method=='POST':
        u=request.form.get('username','').strip(); user=get_user(u)
        if user and check_password_hash(user['password_hash'],request.form.get('password','')):
            session.clear();session['logged_in']=True;session['username']=u;return redirect(url_for('dashboard.index'))
        flash('Incorrect username or password.','error')
    return render_template('login.html')
@auth_bp.post('/logout')
def logout():session.clear();return redirect(url_for('auth.login'))
