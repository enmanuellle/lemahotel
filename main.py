from flask import Flask, render_template, request, redirect, url_for, jsonify
from flask_login import LoginManager
from config import config  # Importamos directamente el diccionario
from models import db, Usuario
from routes import main_bp, auth_bp, crear_usuario_inicial

def create_app(config_name='development'):
    """Factory function para crear la aplicación Flask"""
    
    # Crear la aplicación Flask
    app = Flask(__name__, 
                template_folder='templates',
                static_folder='static')
    
    # Obtener la clase de configuración
    config_class = config.get(config_name, config['default'])
    
    # Crear instancia de la configuración
    config_obj = config_class()
    
    # Configurar Flask manualmente
    app.config['SECRET_KEY'] = config_obj.SECRET_KEY
    app.config['DEBUG'] = config_obj.DEBUG
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = config_obj.SQLALCHEMY_TRACK_MODIFICATIONS
    app.config['SQLALCHEMY_ECHO'] = getattr(config_obj, 'SQLALCHEMY_ECHO', False)
    
    # Obtener la URI de la base de datos desde la propiedad
    app.config['SQLALCHEMY_DATABASE_URI'] = config_obj.SQLALCHEMY_DATABASE_URI
    
    # Configurar otras variables si existen
    for key in ['DB_HOST', 'DB_PORT', 'DB_USER', 'DB_NAME', 
                'LOGIN_VIEW', 'REMEMBER_COOKIE_DURATION', 
                'SESSION_PROTECTION', 'TEMPLATES_AUTO_RELOAD']:
        if hasattr(config_obj, key):
            app.config[key] = getattr(config_obj, key)
    
    # Configurar logging
    import logging
    logging.basicConfig(level=logging.DEBUG if app.config['DEBUG'] else logging.INFO)
    
    # Inicializar extensiones
    db.init_app(app)
    
    # Configurar Flask-Login
    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Por favor inicia sesión para acceder a esta página.'
    login_manager.login_message_category = 'warning'
    
    @login_manager.user_loader
    def load_user(user_id):
        """Callback para cargar el usuario desde la sesión"""
        try:
            return Usuario.query.get(int(user_id))
        except:
            return None
    
    # Registrar blueprints
    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    
    # Ruta para verificar configuración
    @app.route('/config')
    def show_config():
        """Muestra la configuración actual (solo en desarrollo)"""
        if not app.config['DEBUG']:
            return jsonify({'error': 'No disponible en producción'}), 404
        
        # Ocultar contraseña en los logs
        db_uri = app.config.get('SQLALCHEMY_DATABASE_URI', '')
        safe_db_uri = db_uri
        if ':' in db_uri and '@' in db_uri:
            # Ocultar la contraseña
            parts = db_uri.split('://')
            if len(parts) == 2:
                user_pass_host = parts[1].split('@')
                if len(user_pass_host) == 2:
                    user_pass = user_pass_host[0]
                    if ':' in user_pass:
                        user, _ = user_pass.split(':', 1)
                        safe_db_uri = f"{parts[0]}://{user}:****@{user_pass_host[1]}"
        
        config_info = {
            'DEBUG': app.config.get('DEBUG'),
            'DB_HOST': app.config.get('DB_HOST'),
            'DB_NAME': app.config.get('DB_NAME'),
            'DB_USER': app.config.get('DB_USER'),
            'DB_PORT': app.config.get('DB_PORT'),
            'SQLALCHEMY_DATABASE_URI': safe_db_uri,
            'FLASK_ENV': 'development' if app.config.get('DEBUG') else 'production'
        }
        return jsonify(config_info)
    
    # Ruta de prueba de base de datos
    @app.route('/test-db')
    def test_db():
        """Prueba la conexión a la base de datos"""
        try:
            # Intentar una consulta simple
            from sqlalchemy import text
            result = db.session.execute(text('SELECT 1'))
            return jsonify({
                'status': 'success',
                'message': 'Conexión a la base de datos exitosa',
                'result': 'ok'
            })
        except Exception as e:
            return jsonify({
                'status': 'error',
                'message': str(e),
                'config': {
                    'db_host': app.config.get('DB_HOST'),
                    'db_name': app.config.get('DB_NAME'),
                    'db_user': app.config.get('DB_USER'),
                    'has_password': bool(app.config.get('DB_PASSWORD', ''))
                }
            }), 500
    
    # Manejo de errores
    @app.errorhandler(404)
    def page_not_found(e):
        return render_template('errors/404.html'), 404
    
    @app.errorhandler(500)
    def internal_server_error(e):
        app.logger.error(f'Error 500: {str(e)}')
        return render_template('errors/500.html'), 500
    
    @app.errorhandler(401)
    def unauthorized(e):
        return redirect(url_for('auth.login', next=request.path))
    
    # Crear tablas y datos iniciales
    with app.app_context():
        try:
            print(f"\n{'='*60}")
            print("🚀 Iniciando Sistema de Hotelería")
            print(f"{'='*60}")
            
            print(f"📊 Configuración de base de datos:")
            print(f"   Host: {app.config.get('DB_HOST')}")
            print(f"   Puerto: {app.config.get('DB_PORT')}")
            print(f"   Base de datos: {app.config.get('DB_NAME')}")
            print(f"   Usuario: {app.config.get('DB_USER')}")
            
            # Verificar conexión primero
            print(f"\n🔌 Probando conexión a MySQL...")
            from sqlalchemy import text
            try:
                db.session.execute(text('SELECT 1'))
                print("   ✅ Conexión exitosa")
            except Exception as e:
                print(f"   ❌ Error de conexión: {e}")
                print(f"\n⚠ Solución de problemas:")
                print("   1. Verifica que MySQL esté corriendo")
                print("   2. Revisa las credenciales en .env")
                print("   3. Crea la base de datos si no existe:")
                print("      CREATE DATABASE IF NOT EXISTS hoteleria;")
                print("   4. Verifica permisos del usuario")
                raise
            
            # Crear todas las tablas
            print(f"\n🗃️ Creando/verificando tablas...")
            db.create_all()
            print("   ✅ Tablas listas")
            
            # Crear datos iniciales solo en desarrollo
            if config_name == 'development':
                print(f"\n📝 Creando datos iniciales...")
                
                # Primero crear datos básicos
                from routes import crear_datos_iniciales
                try:
                    crear_datos_iniciales()
                    print("   ✅ Datos básicos creados")
                except Exception as e:
                    print(f"   ⚠ Error en datos básicos: {e}")
                
                # Luego crear usuarios
                try:
                    crear_usuario_inicial()
                    print("   ✅ Usuarios de prueba creados")
                except Exception as e:
                    print(f"   ⚠ Error creando usuarios: {e}")
            
            print(f"\n✅ Aplicación lista")
            print(f"✅ Modo: {'🚀 Desarrollo' if app.config['DEBUG'] else '🏭 Producción'}")
            print(f"{'='*60}")
            
        except Exception as e:
            print(f"\n❌ Error durante la inicialización:")
            print(f"   Tipo: {type(e).__name__}")
            print(f"   Mensaje: {str(e)}")
            
            # Mostrar información de ayuda
            print(f"\n🔧 Información para debugging:")
            print(f"   URI de conexión: {app.config.get('SQLALCHEMY_DATABASE_URI', 'No configurada')}")
            
            if "Access denied" in str(e):
                print("\n🔑 Posible problema de credenciales:")
                print("   - Verifica usuario/contraseña en .env")
                print("   - Prueba conectarte con MySQL Workbench o línea de comandos")
            elif "Unknown database" in str(e):
                print("\n🗄️ La base de datos no existe:")
                print("   Ejecuta: CREATE DATABASE hoteleria;")
            elif "Can't connect" in str(e):
                print("\n🔌 MySQL no está corriendo:")
                print("   - Inicia el servicio MySQL")
                print("   - Verifica que el puerto 3306 esté abierto")
    
    return app

if __name__ == '__main__':
    app = create_app('development')
    
    # Configuración del servidor
    host = '0.0.0.0'  # Accesible desde cualquier IP
    port = 5000
    
    print(f"\n🌐 Accesos del sistema:")
    print(f"   - Página principal: http://{host}:{port}/")
    print(f"   - Login: http://{host}:{port}/auth/login")
    print(f"   - Dashboard: http://{host}:{port}/dashboard")
    print(f"   - Test DB: http://{host}:{port}/test-db (debug)")
    print(f"   - Config: http://{host}:{port}/config (debug)")
    
    print(f"\n👤 Usuarios de prueba (creados automáticamente):")
    print("   admin / Admin123! (Administrador)")
    print("   recepcion / Recepcion123! (Recepción)")
    print("   housekeeping / Limpieza123! (Housekeeping)")
    
    print(f"\n📢 Servidor iniciado en puerto {port}")
    print("Presiona Ctrl+C para detener\n")
    
    app.run(host=host, port=port, debug=app.config['DEBUG'])