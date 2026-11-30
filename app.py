import os, sqlite3, secrets, re, io, hmac
from PIL import ImageOps
from pathlib import Path
from flask import Flask, request, session, jsonify, send_from_directory, abort
from werkzeug.security import generate_password_hash, check_password_hash
from PIL import Image
app=Flask(__name__,static_folder='static'); app.config.update(MAX_CONTENT_LENGTH=12*1024*1024,SESSION_COOKIE_HTTPONLY=True,SESSION_COOKIE_SAMESITE='Lax',SESSION_COOKIE_SECURE=os.getenv('HTTPS_ONLY')=='1')
root=Path(os.getenv('DATA_DIR','data')); root.mkdir(parents=True,exist_ok=True)
key=root/'secret'; 
if not key.exists(): key.write_text(secrets.token_hex(32))
app.secret_key=os.getenv('SECRET_KEY') or key.read_text()
def db():
 c=sqlite3.connect(root/'cidade.db'); c.row_factory=sqlite3.Row; return c
with db() as c:
 c.executescript('CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,name TEXT,cpf TEXT,phone TEXT,email TEXT UNIQUE,password TEXT); CREATE TABLE IF NOT EXISTS reports(id INTEGER PRIMARY KEY,user_id INTEGER,category TEXT,description TEXT,lat REAL,lon REAL,photo BLOB,created TEXT DEFAULT CURRENT_TIMESTAMP);')
with db() as c:
 if 'status' not in [r['name'] for r in c.execute('PRAGMA table_info(reports)')]: c.execute("ALTER TABLE reports ADD COLUMN status TEXT DEFAULT 'Recebida'")
@app.before_request
def protect():
 if request.method=='POST' and request.headers.get('X-CSRF')!=session.get('csrf','missing'): abort(403)
@app.get('/')
def home(): return app.send_static_file('index.html')
@app.get('/sw.js')
def sw(): return app.send_static_file('sw.js')
@app.get('/api/me')
def me():
 session.setdefault('csrf',secrets.token_hex(24)); u=None
 if session.get('uid'):
  with db() as c: u=c.execute('SELECT name,email FROM users WHERE id=?',(session['uid'],)).fetchone()
 return jsonify(user=dict(u) if u else None,csrf=session['csrf'])
@app.post('/api/register')
def register():
 d=request.get_json(); name=str(d.get('name','')).strip(); email=str(d.get('email','')).strip().lower(); cpf=re.sub(r'\D','',str(d.get('cpf',''))); phone=re.sub(r'\D','',str(d.get('phone',''))); pw=str(d.get('password',''))
 if not name or len(name)>150 or not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+',email) or len(cpf)!=11 or len(phone) not in (10,11,12,13) or not 8<=len(pw)<=128: return jsonify(error='Confira os campos. Senha: mínimo 8 caracteres.'),400
 try:
  with db() as c: cur=c.execute('INSERT INTO users(name,cpf,phone,email,password) VALUES(?,?,?,?,?)',(name,cpf[-4:],phone,email,generate_password_hash(pw))); uid=cur.lastrowid
 except sqlite3.IntegrityError: return jsonify(error='E-mail já cadastrado.'),409
 session['uid']=uid; return jsonify(ok=True)
@app.post('/api/login')
def login():
 d=request.get_json()
 with db() as c: u=c.execute('SELECT * FROM users WHERE email=?',(str(d.get('email','')).strip().lower(),)).fetchone()
 if not u or not check_password_hash(u['password'],str(d.get('password',''))): return jsonify(error='E-mail ou senha incorretos.'),401
 session['uid']=u['id']; return jsonify(ok=True)
@app.post('/api/logout')
def logout(): session.clear(); return jsonify(ok=True)
@app.route('/api/reports',methods=['GET','POST'])
def reports():
 uid=session.get('uid');
 if not uid: abort(401)
 with db() as c:
  if request.method=='GET': return jsonify([dict(r) for r in c.execute('SELECT id,category,description,lat,lon,created,status FROM reports WHERE user_id=? ORDER BY id DESC',(uid,))])
  cat=request.form.get('category',''); desc=request.form.get('description','').strip()
  if cat not in ['Infraestrutura','Incêndio','Defesa Civil','Lixo e poluição','Iluminação','Outros'] or not 1<=len(desc)<=3000: return jsonify(error='Informe categoria e descrição.'),400
  try:
   lat=float(request.form['lat']); lon=float(request.form['lon']); assert -90<=lat<=90 and -180<=lon<=180
   im=ImageOps.exif_transpose(Image.open(request.files['photo'])); im.thumbnail((1600,1600)); out=io.BytesIO(); im.convert('RGB').save(out,'JPEG',quality=85)
  except Exception: return jsonify(error='Foto ou localização inválida.'),400
  cur=c.execute('INSERT INTO reports(user_id,category,description,lat,lon,photo) VALUES(?,?,?,?,?,?)',(uid,cat,desc,lat,lon,out.getvalue())); return jsonify(id=cur.lastrowid)
@app.get('/api/photo/<int:id>')
def photo(id):
 with db() as c: r=c.execute('SELECT photo FROM reports WHERE id=? AND (user_id=? OR ?=1)',(id,session.get('uid'),int(bool(session.get('admin'))))).fetchone()
 if not r: abort(404)
 return app.response_class(r['photo'],mimetype='image/jpeg',headers={'Cache-Control':'no-store'})
@app.get('/central')
def central(): return app.send_static_file('central.html')
@app.post('/api/admin/login')
def admin_login():
 pw=os.getenv('ADMIN_PASSWORD',''); supplied=str((request.get_json() or {}).get('password',''))
 if not pw or len(pw)<12 or not hmac.compare_digest(pw,supplied): return jsonify(error='Acesso negado ou central não configurada.'),401
 session.clear(); session['admin']=True; session['csrf']=secrets.token_hex(24); return jsonify(ok=True)
@app.get('/api/admin/reports')
def admin_reports():
 if not session.get('admin'): abort(401)
 with db() as c: return jsonify([dict(r) for r in c.execute('SELECT r.id,r.category,r.description,r.lat,r.lon,r.created,r.status,u.name,u.phone,u.email FROM reports r JOIN users u ON u.id=r.user_id ORDER BY r.id DESC')])
@app.get('/api/admin/users')
def admin_users():
 if not session.get('admin'): abort(401)
 with db() as c:
  return jsonify([dict(r) for r in c.execute("SELECT u.id,u.name,u.email,COUNT(r.id) AS total,SUM(CASE WHEN r.status='Resolvida' THEN 1 ELSE 0 END) AS resolved FROM users u LEFT JOIN reports r ON r.user_id=u.id GROUP BY u.id ORDER BY u.id DESC")])
@app.post('/api/admin/status/<int:id>')
def admin_status(id):
 if not session.get('admin'): abort(401)
 status=(request.get_json() or {}).get('status')
 if status not in ('Recebida','Em atendimento','Resolvida'): abort(400)
 with db() as c: c.execute('UPDATE reports SET status=? WHERE id=?',(status,id))
 return jsonify(ok=True)

@app.after_request
def headers(r):
 if request.path.startswith('/api/') or request.path=='/central': r.headers['Cache-Control']='no-store'
 return r
if __name__=='__main__': app.run(host='0.0.0.0',port=int(os.getenv('PORT',8000)))
