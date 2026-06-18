# ==========================
# IMPORTAÇÃO DAS BIBLIOTECAS
# ==========================

from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from functools import wraps
from flask import send_from_directory


# ==========================
# CONFIGURAÇÃO DO FLASK
# ==========================

app = Flask(__name__)

# Chave de sessão
app.config['SECRET_KEY'] = 'troque_esta_chave_por_uma_maior_depois'

# Banco SQLite
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)


# ==========================
# LINK DE AFILIADO
# ==========================

LINK_AFILIADO = "https://www.mercadolivre.com.br/social/connectmax?matt_word=hamiltonschat&matt_tool=15728192&forceInApp=true&ref=BLVCE5iMzTzQVFjP4d3nVSiU%2B%2BKLZHdeKKCzvGzVDjjC8gh4V3WN7kYdxqx%2BBrzkYW2%2BGYFcqw9Y%2BnnxEDvHJ%2FS0DKk8RamX%2FEnJoJoSKkOT5lq0ZNNa7FYj46RuE4uQxKo5%2Ffn5PNZ0sG4I5%2BDqVvcI0RcfAtKhMUFG4zqxJfr40C2cR8CBo6HXb8%2FwI1A4itYXiQXBCJoq6i52OxrIzOcsnFrcIW%2BUHEXF2IvH6U2PFixRWAe4dg%3D%3D"


# ==========================
# TABELA DE USUÁRIOS
# ==========================

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    nome = db.Column(db.String(100), nullable=False)

    email = db.Column(db.String(150), unique=True, nullable=False)

    senha = db.Column(db.String(255), nullable=False)

    data_cadastro = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )
    is_admin = db.Column(
        db.Boolean,
        default=False
    )    


# ==========================
# TABELA DE CLIQUES
# ==========================

class Click(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey('user.id'),
        nullable=False
    )

    data_hora = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    origem = db.Column(
        db.String(50),
        default='Mercado Livre'
    )


# ==========================
# CRIAR BANCO AUTOMATICAMENTE
# ==========================

with app.app_context():
    db.create_all()
# ==========================
# DEFINIR ADMIN PADRÃO
# ==========================

with app.app_context():

    admin = User.query.filter_by(
        email='admin1@teste.com'
    ).first()

    if admin and not admin.is_admin:

        admin.is_admin = True

        db.session.commit()    
# ==========================
# DECORATOR ADMIN
# ==========================

def admin_required(f):

    @wraps(f)
    def decorated_function(*args, **kwargs):

        if 'user_id' not in session:
            return redirect(url_for('login'))

        usuario = User.query.get(session['user_id'])

        if not usuario or not usuario.is_admin:
            flash('Acesso negado.')
            return redirect(url_for('dashboard'))

        return f(*args, **kwargs)

    return decorated_function

# ==========================
# TELA INICIAL
# ==========================

@app.route('/')
def home():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    return redirect(url_for('dashboard'))


# ==========================
# CADASTRO
# ==========================

@app.route('/cadastro', methods=['GET', 'POST'])
def cadastro():

    if request.method == 'POST':

        nome = request.form['nome']
        email = request.form['email']
        senha = request.form['senha']

        usuario_existente = User.query.filter_by(
            email=email
        ).first()

        if usuario_existente:

            flash('Este e-mail já está cadastrado.')

            return redirect(url_for('cadastro'))

        senha_hash = generate_password_hash(senha)

        novo_usuario = User(
            nome=nome,
            email=email,
            senha=senha_hash
        )

        db.session.add(novo_usuario)
        db.session.commit()

        flash('Cadastro realizado com sucesso!')

        return redirect(url_for('login'))

    return render_template('cadastro.html')


# ==========================
# LOGIN
# ==========================

@app.route('/login', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':

        email = request.form['email']
        senha = request.form['senha']

        usuario = User.query.filter_by(
            email=email
        ).first()

        if usuario and check_password_hash(
            usuario.senha,
            senha
        ):

            session['user_id'] = usuario.id

            return redirect(url_for('dashboard'))

        flash('E-mail ou senha inválidos.')

    return render_template('login.html')


# ==========================
# DASHBOARD
# ==========================

@app.route('/dashboard')
def dashboard():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    usuario = User.query.get(
        session['user_id']
    )

    total_cliques = Click.query.filter_by(
        user_id=usuario.id
    ).count()

    return render_template(
        'dashboard.html',
        usuario=usuario,
        total_cliques=total_cliques
    )


# ==========================
# REGISTRAR CLIQUE
# ==========================

@app.route('/abrir-mercadolivre')
def abrir_mercadolivre():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    clique = Click(
        user_id=session['user_id']
    )

    db.session.add(clique)
    db.session.commit()

    return redirect(LINK_AFILIADO)
# ==========================
# ADMIN
# ==========================

@app.route('/admin')
@admin_required
def admin():

    total_usuarios = User.query.count()

    total_cliques = Click.query.count()

    usuarios = User.query.order_by(
        User.id.desc()
    ).all()

    cliques = Click.query.order_by(
        Click.id.desc()
    ).limit(100).all()

    return render_template(
        'admin.html',
        total_usuarios=total_usuarios,
        total_cliques=total_cliques,
        usuarios=usuarios,
        cliques=cliques
    )

# ==========================
# LOGOUT
# ==========================

@app.route('/logout')
def logout():

    session.clear()

    return redirect(url_for('login'))


# ==========================
# INICIAR SERVIDOR
# ==========================
@app.route('/service-worker.js')
def sw():
    return send_from_directory(
        'static',
        'service-worker.js'
    )

if __name__ == '__main__':
    app.run(
        debug=False,
        host='0.0.0.0',
        port=5000
    )