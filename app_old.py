"""
Aplicación Flask para gestión de dispositivos Cisco via Telnet con API GraphQL
Autor: Sistema de Gestión de Red
"""

from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
import logging
from datetime import datetime
import os
from telnet_manager import TelnetManager
from database import init_db, get_db_connection
from models import Device

# IMPORTACIONES CORREGIDAS:
from ariadne import graphql_sync
from ariadne.explorer import ExplorerGraphiQL  # Corregido: era ExplorerGraphQL
from graphql_ariadne import schema
import json


# Configuración de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('cisco_app.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.secret_key = 'cisco_management_secret_key_2024'

# Configuración global
CISCO_SECRET = "cisco123456789"

# Inicializar base de datos
init_db()

# Instancia global del gestor de Telnet
telnet_manager = TelnetManager()
app.add_url_rule(
    '/graphql',
    view_func=GraphQLView.as_view(
        'graphql',
        schema=schema,
        graphiql=True  # Habilita GraphiQL interface para testing
    )
)
# RUTAS CORREGIDAS:

@app.route('/graphql', methods=['GET'])
def graphql_explorer():
    """Interfaz GraphQL Explorer"""
    html = ExplorerGraphiQL().html(None)  # Corregido: era ExplorerGraphQL
    return html

@app.route('/graphql', methods=['POST'])
def graphql_server():
    """GraphQL endpoint para queries y mutations"""
    try:
        from graphql_ariadne import schema
        
        data = request.get_json()
        if not data:
            return jsonify({'error': 'No JSON data provided'}), 400
        
        success, result = graphql_sync(schema, data, debug=app.debug)
        status_code = 200 if success else 400
        return jsonify(result), status_code
        
    except Exception as e:
        logger.error(f"Error en GraphQL: {str(e)}")
        return jsonify({'errors': [{'message': str(e)}]}), 500

# Endpoint de prueba para verificar que funciona
@app.route('/api/test-graphql')
def test_graphql():
    """Endpoint simple para probar GraphQL"""
    try:
        from graphql_ariadne import schema
        
        # Query de prueba
        test_query = {
            'query': '''
                query {
                    vlans {
                        id
                        name
                        status
                    }
                }
            '''
        }
        
        success, result = graphql_sync(schema, test_query)
        
        return jsonify({
            'success': success,
            'result': result,
            'message': 'GraphQL funcionando correctamente' if success else 'Error en GraphQL'
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e),
            'message': 'Error probando GraphQL'
        }), 500


# Endpoints API compatibles con el frontend existente
@app.route('/api/vlans')
def get_vlans_api():
    """API endpoint para obtener VLANs (compatible con frontend existente)"""
    try:
        if not telnet_manager or not telnet_manager.is_connected():
            return jsonify({'error': 'No hay conexión al dispositivo'}), 400
        
        # Usar GraphQL internamente
        query_data = {
            'query': '''
                query {
                    vlans {
                        id
                        name
                        status
                        ports
                    }
                }
            '''
        }
        
        success, result = graphql_sync(schema, query_data)
        
        if not success or 'errors' in result:
            logger.error(f"GraphQL errors en /api/vlans: {result.get('errors', [])}")
            return jsonify({'error': 'Error obteniendo VLANs'}), 500
        
        # Convertir formato GraphQL a formato esperado por frontend
        vlans = []
        if result.get('data') and result['data'].get('vlans'):
            for vlan in result['data']['vlans']:
                vlans.append({
                    'id': vlan['id'],
                    'name': vlan['name'],
                    'status': vlan['status'],
                    'ports': vlan['ports'] or ''
                })
        
        return jsonify({'vlans': vlans})
        
    except Exception as e:
        logger.error(f"Error en /api/vlans: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/users')
def get_users_api():
    """API endpoint para obtener usuarios"""
    try:
        if not telnet_manager or not telnet_manager.is_connected():
            return jsonify({'error': 'No hay conexión al dispositivo'}), 400
        
        # Usar GraphQL internamente
        query_data = {
            'query': '''
                query {
                    users {
                        username
                        privilege
                        status
                    }
                }
            '''
        }
        
        success, result = graphql_sync(schema, query_data)
        
        if not success or 'errors' in result:
            logger.error(f"GraphQL errors en /api/users: {result.get('errors', [])}")
            return jsonify({'error': 'Error obteniendo usuarios'}), 500
        
        # Convertir formato
        users = []
        if result.get('data') and result['data'].get('users'):
            for user in result['data']['users']:
                users.append({
                    'username': user['username'],
                    'privilege': user['privilege'],
                    'status': user['status']
                })
        
        return jsonify({'users': users})
        
    except Exception as e:
        logger.error(f"Error en /api/users: {str(e)}")
        return jsonify({'error': str(e)}), 500
    

# Modifica tu endpoint de VLANs para usar GraphQL internamente
@app.route('/api/vlans-graphql')
def get_vlans_graphql():
    """API endpoint para obtener VLANs (compatible con frontend existente)"""
    try:
        if not telnet_manager or not telnet_manager.is_connected():
            return jsonify({'error': 'No hay conexión al dispositivo'}), 400
        
        # Usar GraphQL internamente
        from graphql import execute
        query = """
        query {
            vlans {
                id
                name
                status
                ports
            }
        }
        """
        
        result = execute(schema, query)
        
        if result.errors:
            logger.error(f"GraphQL errors en /api/vlans: {result.errors}")
            return jsonify({'error': 'Error obteniendo VLANs'}), 500
        
        # Convertir formato GraphQL a formato esperado por frontend
        vlans = []
        if result.data and result.data.get('vlans'):
            for vlan in result.data['vlans']:
                vlans.append({
                    'id': vlan['id'],
                    'name': vlan['name'],
                    'status': vlan['status'],
                    'ports': vlan['ports'] or ''
                })
        
        return jsonify({'vlans': vlans})
        
    except Exception as e:
        logger.error(f"Error en /api/vlans: {str(e)}")
        return jsonify({'error': str(e)}), 500

# Endpoint similar para usuarios
@app.route('/api/users-graphql')
def get_users_graphql():
    """API endpoint para obtener usuarios"""
    try:
        if not telnet_manager or not telnet_manager.is_connected():
            return jsonify({'error': 'No hay conexión al dispositivo'}), 400
        
        # Usar GraphQL internamente
        from graphql import execute
        query = """
        query {
            users {
                username
                privilege
                status
            }
        }
        """
        
        result = execute(schema, query)
        
        if result.errors:
            logger.error(f"GraphQL errors en /api/users: {result.errors}")
            return jsonify({'error': 'Error obteniendo usuarios'}), 500
        
        # Convertir formato
        users = []
        if result.data and result.data.get('users'):
            for user in result.data['users']:
                users.append({
                    'username': user['username'],
                    'privilege': user['privilege'],
                    'status': user['status']
                })
        
        return jsonify({'users': users})
        
    except Exception as e:
        logger.error(f"Error en /api/users: {str(e)}")
        return jsonify({'error': str(e)}), 500
    

@app.route('/')
def index():
    """Página principal - formulario de conexión Telnet"""
    return render_template('index.html')

@app.route('/connect', methods=['POST'])
def connect():
    ip = request.form.get('ip')
    username = request.form.get('username')
    password = request.form.get('password')

    # Validación básica
    if not all([ip, username, password]):
        flash('Todos los campos son obligatorios', 'danger')
        return redirect(url_for('index'))

    try:
        logger.info(f"Intento de conexión a {ip} con usuario {username}")

        # Intentar conexión Telnet
        success = telnet_manager.connect(ip, username, password, CISCO_SECRET)

        if success:
            # Guardar datos de sesión
            session['connected'] = True
            session['device_ip'] = ip
            session['username'] = username

            # Registrar dispositivo en la base de datos
            conn = get_db_connection()
            conn.execute('''
                INSERT OR REPLACE INTO devices (ip, hostname, status, last_connected)
                VALUES (?, ?, ?, ?)
            ''', (ip, f'Router-{ip}', 'Connected', datetime.now()))
            conn.commit()
            conn.close()

            flash(f'Conectado exitosamente a {ip}', 'success')
            logger.info(f"Conexión exitosa a {ip}")
            return redirect(url_for('dashboard'))
        else:
            flash(f'Error al conectar con {ip}. Verifique credenciales.', 'danger')
            logger.warning(f"Fallo de conexión a {ip} con usuario {username}")
            return redirect(url_for('index'))

    except Exception as e:
        flash(f'Error de conexión: {str(e)}', 'danger')
        logger.error(f"Error de conexión a {ip}: {str(e)}")
        return redirect(url_for('index'))

@app.route('/dashboard')
def dashboard():
    """Dashboard principal con estadísticas y controles"""
    if not session.get('connected'):
        flash('Debe conectarse primero', 'warning')
        return redirect(url_for('index'))
    
    device_ip = session.get('device_ip')
    
    # Obtener estadísticas del dispositivo
    try:
        device_info = telnet_manager.get_device_info()
        vlans_count = len(telnet_manager.get_vlans())
        users_count = len(telnet_manager.get_users())
        
        # Obtener dispositivos de la base de datos
        conn = get_db_connection()
        devices = conn.execute('SELECT * FROM devices ORDER BY last_connected DESC').fetchall()
        conn.close()
        
        stats = {
            'device_ip': device_ip,
            'device_info': device_info,
            'vlans_count': vlans_count,
            'users_count': users_count,
            'devices': devices
        }
        
    except Exception as e:
        logger.error(f"Error obteniendo estadísticas: {str(e)}")
        stats = {
            'device_ip': device_ip,
            'device_info': {'hostname': 'N/A', 'version': 'N/A'},
            'vlans_count': 0,
            'users_count': 0,
            'devices': []
        }
    
    return render_template('dashboard.html', stats=stats)

@app.route('/devices')
def devices():
    """Gestión de dispositivos"""
    if not session.get('connected'):
        return redirect(url_for('index'))
    
    conn = get_db_connection()
    devices = conn.execute('SELECT * FROM devices ORDER BY last_connected DESC').fetchall()
    conn.close()
    
    return render_template('devices.html', devices=devices)

@app.route('/api/debug')
def debug_endpoint():
    if not telnet_manager or not telnet_manager.is_connected():
        return jsonify({'error': 'No conectado'}), 400
    
    debug_info = telnet_manager.debug_connection()
    return jsonify(debug_info)

@app.route('/vlans/create', methods=['POST'])
def create_vlan():
    if not session.get('connected'):
        flash('Debe conectarse primero', 'warning')
        return redirect(url_for('index'))

    vlan_id = request.form.get('vlan_id')
    vlan_name = request.form.get('vlan_name')

    try:
        vlan_id = int(vlan_id)
    except ValueError:
        flash('ID de VLAN debe ser un número entero', 'danger')
        return redirect(url_for('vlans'))

    try:
        # En lugar de validar la conexión, enviamos el comando y manejamos excepción si falla
        success = telnet_manager.create_vlan(vlan_id, vlan_name)
        if success:
            flash(f'VLAN {vlan_id} - {vlan_name} creada correctamente', 'success')
        else:
            flash(f'Error creando VLAN {vlan_id}', 'danger')
    except Exception as e:
        logger.error(f"Excepción al crear VLAN: {str(e)}")
        flash(f'Error inesperado creando VLAN: {str(e)}', 'danger')

    return redirect(url_for('vlans'))
# Agrega este endpoint temporal a tu app.py para debugging

@app.route('/api/debug-vlans-config')
def debug_vlans_config():
    """Debug endpoint para analizar VLANs en configuración"""
    if not telnet_manager or not telnet_manager.is_connected():
        return jsonify({'error': 'No conectado'}), 400
    
    try:
        # Probar diferentes comandos
        results = {}
        
        # Comando 1: Buscar VLANs en config
        try:
            results['vlan_config'] = telnet_manager.send_command("show running-config | include vlan")
        except Exception as e:
            results['vlan_config_error'] = str(e)
        
        # Comando 2: Buscar interfaces VLAN
        try:
            results['vlan_interfaces'] = telnet_manager.send_command("show running-config | include interface.Vlan")
        except Exception as e:
            results['vlan_interfaces_error'] = str(e)
        
        # Comando 3: Configuración completa (primeras 2000 chars)
        try:
            full_config = telnet_manager.send_command("show running-config")
            results['full_config_sample'] = full_config[:2000] if full_config else "Empty"
        except Exception as e:
            results['full_config_error'] = str(e)
        
        # Comando 4: Intentar vlan database
        try:
            results['vlan_database'] = telnet_manager.send_command("show vlan-switch")
        except Exception as e:
            results['vlan_database_error'] = str(e)
        
        # Parsear con el nuevo método
        try:
            results['parsed_vlans'] = telnet_manager.get_vlans()
        except Exception as e:
            results['parsed_vlans_error'] = str(e)
        
        return jsonify(results)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    
@app.route('/api/test-connection')
def test_connection():
    if not telnet_manager:
        return jsonify({'error': 'Manager no inicializado'}), 400
    
    return jsonify({
        'is_connected': telnet_manager.is_connected(),
        'device_ip': telnet_manager.device_ip,
        'last_activity': telnet_manager.last_activity
    })


@app.route('/vlans')
def vlans():
    """Gestión de VLANs"""
    if not session.get('connected'):
        return redirect(url_for('index'))
    
    try:
        vlans_data = telnet_manager.get_vlans()
    except Exception as e:
        logger.error(f"Error obteniendo VLANs: {str(e)}")
        vlans_data = []
        flash('Error al obtener VLANs del dispositivo', 'danger')
    
    return render_template('vlans.html', vlans=vlans_data)

@app.route('/users')
def users():
    """Gestión de usuarios"""
    if not session.get('connected'):
        return redirect(url_for('index'))
    
    try:
        users_data = telnet_manager.get_users()
    except Exception as e:
        logger.error(f"Error obteniendo usuarios: {str(e)}")
        users_data = []
        flash('Error al obtener usuarios del dispositivo', 'danger')
    
    return render_template('users.html', users=users_data)

@app.route('/configurations')
def configurations():
    """Gestión de configuraciones"""
    if not session.get('connected'):
        return redirect(url_for('index'))
    
    try:
        config_data = telnet_manager.get_running_config()
    except Exception as e:
        logger.error(f"Error obteniendo configuración: {str(e)}")
        config_data = "Error al obtener configuración"
        flash('Error al obtener configuración del dispositivo', 'danger')
    
    return render_template('configurations.html', config=config_data)

@app.route('/backup')
def backup():
    """Exportar backup de la configuración"""
    if not session.get('connected'):
        return redirect(url_for('index'))
    
    try:
        config = telnet_manager.get_running_config()
        device_ip = session.get('device_ip')
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        # Crear archivo de backup
        backup_filename = f'backup_{device_ip}_{timestamp}.txt'
        backup_path = os.path.join('backups', backup_filename)
        
        # Crear directorio si no existe
        os.makedirs('backups', exist_ok=True)
        
        with open(backup_path, 'w') as f:
            f.write(f"# Backup de configuración\n")
            f.write(f"# Dispositivo: {device_ip}\n")
            f.write(f"# Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"# Usuario: {session.get('username')}\n")
            f.write("\n" + "="*50 + "\n\n")
            f.write(config)
        
        flash(f'Backup creado: {backup_filename}', 'success')
        logger.info(f"Backup creado: {backup_path}")
        
    except Exception as e:
        flash(f'Error creando backup: {str(e)}', 'danger')
        logger.error(f"Error creando backup: {str(e)}")
    
    return redirect(url_for('configurations'))

@app.route('/disconnect')
def disconnect():
    """Desconectar del dispositivo"""
    try:
        device_ip = session.get('device_ip')
        telnet_manager.disconnect()
        
        # Actualizar estado en la base de datos
        if device_ip:
            conn = get_db_connection()
            conn.execute('UPDATE devices SET status = ? WHERE ip = ?', ('Disconnected', device_ip))
            conn.commit()
            conn.close()
        
        session.clear()
        flash('Desconectado exitosamente', 'info')
        logger.info(f"Desconectado de {device_ip}")
        
    except Exception as e:
        logger.error(f"Error al desconectar: {str(e)}")
    
    return redirect(url_for('index'))

@app.route('/status')
def status():
    """Endpoint para verificar estado de conexión"""
    return jsonify({
        'connected': session.get('connected', False),
        'device_ip': session.get('device_ip', None),
        'timestamp': datetime.now().isoformat()
    })

# Configurar GraphQL endpoint
app.add_url_rule(
    '/graphql',
    view_func=GraphQLView.as_view('graphql_view', schema=schema)
)

@app.context_processor
def utility_processor():
    """Inyectar funciones útiles en todos los templates"""
    return {
        'now': datetime.now,
        'connected': session.get('connected', False),
        'device_ip': session.get('device_ip', 'N/A')
    }

if __name__ == '__main__':
    print("""
    ╔══════════════════════════════════════╗
    ║     Cisco Telnet Management App      ║
    ║              Iniciando...            ║
    ╚══════════════════════════════════════╝
    
    Para ejecutar en VS Code:
    1. Abrir terminal integrada (Ctrl+`)
    2. Instalar dependencias: pip install -r requirements.txt
    3. Ejecutar: python app.py
    4. Abrir navegador en: http://localhost:5000
    
    GraphQL Playground disponible en: http://localhost:5000/graphql
    """)
    
    app.run(debug=True, host='0.0.0.0', port=5000)