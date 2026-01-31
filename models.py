from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
import enum

db = SQLAlchemy()

class RolUsuario(str, enum.Enum):
    """Enumeración de roles de usuario"""
    ADMIN = 'ADMIN'
    GERENTE = 'GERENTE'
    RECEPCION = 'RECEPCION'
    HOUSEKEEPING = 'HOUSEKEEPING'
    RESTAURANTE = 'RESTAURANTE'
    INVENTARIO = 'INVENTARIO'
    CONTABILIDAD = 'CONTABILIDAD'

class Usuario(UserMixin, db.Model):
    __tablename__ = 'usuario'
    
    # Columnas principales (exactamente como tu tabla MySQL)
    id_usuario = db.Column('id_usuario', db.Integer, primary_key=True)
    id_empleado = db.Column('id_empleado', db.Integer, nullable=True)
    username = db.Column('username', db.String(50), unique=True, nullable=False)
    password_hash = db.Column('password_hash', db.String(255), nullable=False)
    email = db.Column('email', db.String(100), nullable=True)
    rol = db.Column('rol', db.Enum(*[r.value for r in RolUsuario]), default=RolUsuario.RECEPCION.value)
    id_empresa = db.Column('id_empresa', db.Integer, nullable=False, default=1)
    id_sucursal = db.Column('id_sucursal', db.Integer, nullable=True)
    activo = db.Column('activo', db.Boolean, default=True)
    fecha_creacion = db.Column('fecha_creacion', db.DateTime, default=datetime.utcnow)
    ultimo_login = db.Column('ultimo_login', db.DateTime, nullable=True)
    
    # Flask-Login requiere el método get_id()
    def get_id(self):
        return str(self.id_usuario)
    
    def set_password(self, password):
        """Genera un hash de la contraseña"""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """Verifica la contraseña"""
        return check_password_hash(self.password_hash, password)
    
    def actualizar_ultimo_login(self):
        """Actualiza la fecha del último login"""
        self.ultimo_login = datetime.utcnow()
    
    def tiene_rol(self, *roles):
        """Verifica si el usuario tiene alguno de los roles especificados"""
        if isinstance(self.rol, RolUsuario):
            rol_actual = self.rol.value
        else:
            rol_actual = self.rol
            
        roles_str = [r.value if isinstance(r, RolUsuario) else r for r in roles]
        return rol_actual in roles_str
    
    def es_admin(self):
        """Verifica si el usuario es administrador"""
        return self.tiene_rol('ADMIN')
    
    def es_gerente_o_admin(self):
        """Verifica si el usuario es gerente o administrador"""
        return self.tiene_rol('ADMIN', 'GERENTE')
    
    @property
    def rol_display(self):
        """Retorna el nombre del rol en formato legible"""
        roles_display = {
            'ADMIN': 'Administrador',
            'GERENTE': 'Gerente',
            'RECEPCION': 'Recepción',
            'HOUSEKEEPING': 'Ama de Llaves',
            'RESTAURANTE': 'Restaurante',
            'INVENTARIO': 'Inventario',
            'CONTABILIDAD': 'Contabilidad'
        }
        return roles_display.get(self.rol, self.rol)
    
    @property
    def esta_activo(self):
        """Propiedad para compatibilidad con Flask-Login"""
        return self.activo
    
    def __repr__(self):
        return f'<Usuario {self.username} ({self.rol})>'

# Modelos de ejemplo para las relaciones (ajusta según tu base de datos)
class Empresa(db.Model):
    __tablename__ = 'empresa'
    id_empresa = db.Column('id_empresa', db.Integer, primary_key=True)
    nombre = db.Column('nombre', db.String(100), nullable=False)
    ruc = db.Column('ruc', db.String(20), nullable=True)
    direccion = db.Column('direccion', db.String(200), nullable=True)
    telefono = db.Column('telefono', db.String(20), nullable=True)
    
    def __repr__(self):
        return f'<Empresa {self.nombre}>'

class Sucursal(db.Model):
    __tablename__ = 'sucursal'
    id_sucursal = db.Column('id_sucursal', db.Integer, primary_key=True)
    id_empresa = db.Column('id_empresa', db.Integer, nullable=False)
    nombre = db.Column('nombre', db.String(100), nullable=False)
    direccion = db.Column('direccion', db.String(200), nullable=True)
    telefono = db.Column('telefono', db.String(20), nullable=True)
    
    def __repr__(self):
        return f'<Sucursal {self.nombre}>'