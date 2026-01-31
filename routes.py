from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify, current_app
from flask_login import login_user, logout_user, login_required, current_user
from models import db, Usuario, RolUsuario, Empresa, Sucursal
from werkzeug.security import check_password_hash
from datetime import datetime
import functools

# Crear blueprints
auth_bp = Blueprint('auth', __name__, url_prefix='/auth')
main_bp = Blueprint('main', __name__)

# Decorador para verificar roles
def rol_requerido(*roles):
    """Decorador para verificar que el usuario tenga uno de los roles especificados"""
    def decorator(f):
        @functools.wraps(f)
        @login_required
        def decorated_function(*args, **kwargs):
            if not current_user.tiene_rol(*roles):
                flash('No tienes permisos para acceder a esta página.', 'error')
                return redirect(url_for('main.dashboard'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator

@main_bp.route('/')
def index():
    """Página principal"""
    return render_template('index.html')

@main_bp.route('/dashboard')
@login_required
def dashboard():
    """Dashboard principal según el rol del usuario"""
    if not current_user.activo:
        flash('Tu cuenta está desactivada. Contacta al administrador.', 'warning')
        logout_user()
        return redirect(url_for('auth.login'))
    
    # Obtener información de la empresa y sucursal si existen
    empresa = None
    sucursal = None
    
    try:
        empresa = Empresa.query.get(current_user.id_empresa)
        if current_user.id_sucursal:
            sucursal = Sucursal.query.get(current_user.id_sucursal)
    except:
        pass  # Ignorar errores si las tablas no existen
    
    return render_template('dashboard.html', 
                         empresa=empresa, 
                         sucursal=sucursal,
                         RolUsuario=RolUsuario)

# Ruta para crear empresa inicial si no existe
@main_bp.route('/crear-datos-iniciales')
def crear_datos_iniciales():
    """Crea datos iniciales para pruebas"""
    try:
        # Crear empresa si no existe
        empresa = Empresa.query.filter_by(id_empresa=1).first()
        if not empresa:
            empresa = Empresa(
                id_empresa=1,
                nombre='Hotel Principal',
                ruc='12345678901',
                direccion='Av. Principal 123',
                telefono='01-2345678'
            )
            db.session.add(empresa)
        
        # Crear sucursal si no existe
        sucursal = Sucursal.query.filter_by(id_sucursal=1).first()
        if not sucursal:
            sucursal = Sucursal(
                id_sucursal=1,
                id_empresa=1,
                nombre='Sucursal Central',
                direccion='Av. Central 456',
                telefono='01-8765432'
            )
            db.session.add(sucursal)
        
        db.session.commit()
        return 'Datos iniciales creados exitosamente'
    except Exception as e:
        return f'Error al crear datos iniciales: {str(e)}'

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """Ruta para el login de usuarios"""
    # Si ya está autenticado, redirigir al dashboard
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        
        # Validaciones básicas
        if not username or not password:
            flash('Por favor ingresa usuario y contraseña', 'error')
            return render_template('auth/login.html')
        
        # Buscar usuario
        usuario = Usuario.query.filter_by(username=username).first()
        
        # Verificar credenciales
        if not usuario:
            flash('Usuario o contraseña incorrectos', 'error')
            return render_template('auth/login.html')
        
        if not usuario.activo:
            flash('Tu cuenta está desactivada. Contacta al administrador.', 'error')
            return render_template('auth/login.html')
        
        if not usuario.check_password(password):
            flash('Usuario o contraseña incorrectos', 'error')
            return render_template('auth/login.html')
        
        # Actualizar último login
        usuario.ultimo_login = datetime.utcnow()
        db.session.commit()
        
        # Iniciar sesión
        login_user(usuario, remember=True)
        
        # Registrar login en logs
        current_app.logger.info(f'Usuario {username} inició sesión desde {request.remote_addr}')
        
        # Redirigir según el rol
        next_page = request.args.get('next')
        if not next_page or not next_page.startswith('/'):
            next_page = url_for('main.dashboard')
        
        flash(f'¡Bienvenido {usuario.username}!', 'success')
        return redirect(next_page)
    
    return render_template('auth/login.html')

@auth_bp.route('/logout')
@login_required
def logout():
    """Ruta para cerrar sesión"""
    username = current_user.username
    logout_user()
    flash('Has cerrado sesión exitosamente.', 'info')
    current_app.logger.info(f'Usuario {username} cerró sesión')
    return redirect(url_for('main.index'))

# Rutas de ejemplo para diferentes roles
@main_bp.route('/admin/panel')
@rol_requerido('ADMIN')
def panel_admin():
    """Panel de administración"""
    return render_template('admin/panel.html')

@main_bp.route('/recepcion/panel')
@rol_requerido('RECEPCION', 'ADMIN', 'GERENTE')
def panel_recepcion():
    """Panel de recepción"""
    return render_template('recepcion/panel.html')

@main_bp.route('/housekeeping/panel')
@rol_requerido('HOUSEKEEPING', 'ADMIN', 'GERENTE')
def panel_housekeeping():
    """Panel de housekeeping"""
    return render_template('housekeeping/panel.html')

# API para verificar estado de sesión
@main_bp.route('/api/session-status')
def session_status():
    """Endpoint para verificar el estado de la sesión"""
    if current_user.is_authenticated:
        return jsonify({
            'authenticated': True,
            'username': current_user.username,
            'rol': current_user.rol,
            'rol_display': current_user.rol_display
        })
    return jsonify({'authenticated': False})

# Función para crear usuario administrador inicial
def crear_usuario_inicial():
    """Crea usuarios iniciales para pruebas"""
    try:
        # Verificar si ya existe el admin
        admin = Usuario.query.filter_by(username='admin').first()
        if not admin:
            admin = Usuario(
                username='admin',
                email='admin@hotel.com',
                rol=RolUsuario.ADMIN.value,
                id_empresa=1,
                id_sucursal=1
            )
            admin.set_password('Admin123!')
            db.session.add(admin)
            print("✓ Usuario admin creado: admin / Admin123!")
        
        # Crear usuario de recepción
        recepcion = Usuario.query.filter_by(username='recepcion').first()
        if not recepcion:
            recepcion = Usuario(
                username='recepcion',
                email='recepcion@hotel.com',
                rol=RolUsuario.RECEPCION.value,
                id_empresa=1,
                id_sucursal=1
            )
            recepcion.set_password('Recepcion123!')
            db.session.add(recepcion)
            print("✓ Usuario recepción creado: recepcion / Recepcion123!")
        
        # Crear usuario housekeeping
        housekeeping = Usuario.query.filter_by(username='housekeeping').first()
        if not housekeeping:
            housekeeping = Usuario(
                username='housekeeping',
                email='limpieza@hotel.com',
                rol=RolUsuario.HOUSEKEEPING.value,
                id_empresa=1,
                id_sucursal=1
            )
            housekeeping.set_password('Limpieza123!')
            db.session.add(housekeeping)
            print("✓ Usuario housekeeping creado: housekeeping / Limpieza123!")
        
        db.session.commit()
        
    except Exception as e:
        print(f"⚠ Error al crear usuarios iniciales: {e}")
        db.session.rollback()