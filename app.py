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

# IMPORTACIONES GRAPHQL CORREGIDAS:
from ariadne import graphql_sync
from ariadne.explorer import ExplorerGraphiQL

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

# =============================================
# RUTAS GRAPHQL CORREGIDAS (SIN DUPLICADOS)
# =============================================

@app.route('/graphql', methods=['GET'])
def graphql_explorer():
    """Interfaz GraphQL Explorer"""
    try:
        html = ExplorerGraphiQL().html(None)
        return html
    except Exception as e:
        logger.error(f"Error en GraphQL Explorer: {str(e)}")
        return f"Error cargando GraphQL Explorer: {str(e)}", 500

# En tu app.py, reemplaza la función graphql_server con esta versión corregida:

@app.route('/graphql', methods=['POST'])
def graphql_server():
    """GraphQL endpoint para queries y mutations - CORREGIDO"""
    try:
        from graphql_ariadne import schema
        
        data = request.get_json()
        if not data:
            return jsonify({'errors': [{'message': 'No JSON data provided'}]}), 400
        
        logger.debug(f"GraphQL request: {data}")
        
        # CORRECCIÓN: Pasar telnet_manager en el contexto
        context_value = {
            "request": request,
            "telnet_manager": telnet_manager  # ← Agregar esta línea
        }
        
        success, result = graphql_sync(
            schema, 
            data,
            context_value=context_value,  # ← Usar el contexto corregido
            debug=app.debug
        )
        
        logger.debug(f"GraphQL response success: {success}")
        logger.debug(f"GraphQL response: {result}")
        
        status_code = 200 if success else 400
        return jsonify(result), status_code
        
    except Exception as e:
        logger.error(f"Error en GraphQL endpoint: {str(e)}")
        return jsonify({'errors': [{'message': f'Internal server error: {str(e)}'}]}), 500
# =============================================
# ENDPOINTS DE PRUEBA
# =============================================

@app.route('/api/test-graphql')
def test_graphql():
    """Endpoint simple para probar GraphQL"""
    try:
        from graphql_ariadne import schema
        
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

@app.route('/api/test-simple')
def test_simple():
    """Test simple sin GraphQL"""
    try:
        if not telnet_manager or not telnet_manager.is_connected():
            return jsonify({'error': 'No conectado', 'connected': False})
        
        vlans = telnet_manager.get_vlans()
        
        return jsonify({
            'success': True,
            'connected': True,
            'vlans_count': len(vlans),
            'vlans_sample': vlans[:3] if vlans else [],
            'message': 'Conexión y VLANs funcionando'
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

# =============================================
# ENDPOINTS API ORIGINALES (MANTENIDOS)
# =============================================

@app.route('/api/vlans')
def get_vlans_api():
    """API endpoint original para obtener VLANs"""
    try:
        if not telnet_manager or not telnet_manager.is_connected():
            return jsonify({'error': 'No hay conexión al dispositivo'}), 400
        
        vlans_data = telnet_manager.get_vlans()
        return jsonify({'vlans': vlans_data})
        
    except Exception as e:
        logger.error(f"Error en /api/vlans: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/users')
def get_users_api():
    """API endpoint original para obtener usuarios"""
    try:
        if not telnet_manager or not telnet_manager.is_connected():
            return jsonify({'error': 'No hay conexión al dispositivo'}), 400
        
        users_data = telnet_manager.get_users()
        return jsonify({'users': users_data})
        
    except Exception as e:
        logger.error(f"Error en /api/users: {str(e)}")
        return jsonify({'error': str(e)}), 500

# =============================================
# ENDPOINTS ADICIONALES CON GRAPHQL
# =============================================

@app.route('/api/vlans-graphql')
def get_vlans_graphql():
    """API endpoint que usa GraphQL internamente"""
    try:
        if not telnet_manager or not telnet_manager.is_connected():
            return jsonify({'error': 'No hay conexión al dispositivo'}), 400
        
        from graphql_ariadne import schema
        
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
            logger.error(f"GraphQL errors: {result.get('errors', [])}")
            return jsonify({'error': 'Error obteniendo VLANs'}), 500
        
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
        logger.error(f"Error en /api/vlans-graphql: {str(e)}")
        return jsonify({'error': str(e)}), 500

# =============================================
# RUTAS WEB PRINCIPALES
# =============================================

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

# Agregar este endpoint a tu app.py

@app.route('/api/reconnect')
def reconnect():
    """Reconectar automáticamente usando datos de sesión"""
    try:
        if not session.get('connected'):
            return jsonify({
                'success': False,
                'message': 'No hay datos de sesión para reconectar'
            }), 400
        
        # Obtener datos de la sesión anterior
        ip = session.get('device_ip')
        username = session.get('username')
        
        if not ip or not username:
            return jsonify({
                'success': False,
                'message': 'Faltan datos de conexión en la sesión'
            }), 400
        
        # Nota: En un caso real, necesitarías almacenar la contraseña de forma segura
        # Por ahora, requerir reconexión manual
        return jsonify({
            'success': False,
            'message': f'Conexión perdida con {ip}. Por favor reconéctese manualmente.',
            'action': 'manual_reconnect',
            'device_ip': ip,
            'username': username
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/connection-status')
def connection_status():
    """Estado detallado de la conexión"""
    try:
        status = {
            'session_connected': session.get('connected', False),
            'session_device_ip': session.get('device_ip'),
            'session_username': session.get('username'),
            'telnet_manager_exists': telnet_manager is not None,
            'telnet_manager_connected': False,
            'telnet_manager_device_ip': None,
            'last_activity': None
        }
        
        if telnet_manager:
            status['telnet_manager_connected'] = telnet_manager.is_connected()
            status['telnet_manager_device_ip'] = getattr(telnet_manager, 'device_ip', None)
            status['last_activity'] = getattr(telnet_manager, 'last_activity', None)
        
        return jsonify(status)
        
    except Exception as e:
        return jsonify({
            'error': str(e),
            'status': 'error'
        }), 500

@app.route('/api/force-disconnect')
def force_disconnect():
    """Forzar desconexión y limpiar estado"""
    try:
        # Limpiar telnet_manager
        if telnet_manager:
            try:
                telnet_manager.disconnect()
            except:
                pass
            
            # Resetear estados
            telnet_manager.connected = False
            telnet_manager.device_ip = None
            if hasattr(telnet_manager, 'connection'):
                telnet_manager.connection = None
        
        # Limpiar sesión
        device_ip = session.get('device_ip')
        session.clear()
        
        # Actualizar base de datos
        if device_ip:
            conn = get_db_connection()
            conn.execute('UPDATE devices SET status = ? WHERE ip = ?', ('Disconnected', device_ip))
            conn.commit()
            conn.close()
        
        return jsonify({
            'success': True,
            'message': 'Desconexión forzada completada',
            'redirect': '/'
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
@app.route('/api/debug-vlan-detailed')
def debug_vlan_detailed():
    """Debug súper detallado de VLANs"""
    if not telnet_manager or not telnet_manager.is_connected():
        return jsonify({'error': 'No conectado'}), 400
    
    try:
        results = {
            'connection_status': 'Connected',
            'device_ip': telnet_manager.device_ip,
            'commands_tested': []
        }
        
        # Lista de comandos a probar
        commands_to_test = [
            "show vlan brief",
            "show vlan",
            "show vlan summary", 
            "show running-config | include vlan",
            "show running-config | include interface",
            "show vlan-switch",
            "show running-config"
        ]
        
        for cmd in commands_to_test:
            try:
                logger.info(f"Ejecutando comando: {cmd}")
                output = telnet_manager.send_command(cmd)
                
                # Analizar la respuesta
                analysis = {
                    'command': cmd,
                    'success': True,
                    'output_length': len(output),
                    'raw_output': output,
                    'first_500_chars': output[:500] if output else 'Empty',
                    'lines_count': len(output.split('\n')) if output else 0,
                    'contains_vlan_keyword': 'vlan' in output.lower() if output else False,
                    'contains_numbers': any(char.isdigit() for char in output) if output else False
                }
                
                # Buscar patrones de VLAN en la salida
                if output:
                    lines = output.split('\n')
                    vlan_patterns_found = []
                    
                    for i, line in enumerate(lines):
                        line = line.strip()
                        if not line:
                            continue
                        
                        # Buscar líneas que empiecen con números
                        if re.match(r'^\d+', line):
                            vlan_patterns_found.append({
                                'line_number': i,
                                'content': line,
                                'starts_with_number': True
                            })
                        
                        # Buscar la palabra 'vlan' en la línea
                        if 'vlan' in line.lower():
                            vlan_patterns_found.append({
                                'line_number': i,
                                'content': line,
                                'contains_vlan': True
                            })
                    
                    analysis['vlan_patterns_found'] = vlan_patterns_found[:10]  # Primeros 10
                
                results['commands_tested'].append(analysis)
                
            except Exception as e:
                results['commands_tested'].append({
                    'command': cmd,
                    'success': False,
                    'error': str(e)
                })
        
        # Probar el método get_vlans actual
        try:
            current_vlans = telnet_manager.get_vlans()
            results['current_get_vlans_result'] = {
                'vlans_count': len(current_vlans),
                'vlans': current_vlans
            }
        except Exception as e:
            results['current_get_vlans_error'] = str(e)
        
        return jsonify(results)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/test-vlan-create')
def test_vlan_create():
    """Test de creación de VLAN directa"""
    if not telnet_manager or not telnet_manager.is_connected():
        return jsonify({'error': 'No conectado'}), 400
    
    try:
        # Intentar crear una VLAN de prueba
        test_vlan_id = 999
        test_vlan_name = "TEST_DEBUG"
        
        logger.info(f"Intentando crear VLAN {test_vlan_id} para prueba")
        
        result = {
            'test_vlan_id': test_vlan_id,
            'test_vlan_name': test_vlan_name,
            'steps': []
        }
        
        # Paso 1: Ver VLANs antes
        try:
            vlans_before = telnet_manager.get_vlans()
            result['steps'].append({
                'step': 'vlans_before',
                'success': True,
                'vlans_count': len(vlans_before),
                'vlans': vlans_before
            })
        except Exception as e:
            result['steps'].append({
                'step': 'vlans_before',
                'success': False,
                'error': str(e)
            })
        
        # Paso 2: Crear VLAN
        try:
            create_success = telnet_manager.create_vlan(test_vlan_id, test_vlan_name)
            result['steps'].append({
                'step': 'create_vlan',
                'success': create_success,
                'result': create_success
            })
        except Exception as e:
            result['steps'].append({
                'step': 'create_vlan',
                'success': False,
                'error': str(e)
            })
        
        # Paso 3: Ver VLANs después
        try:
            vlans_after = telnet_manager.get_vlans()
            result['steps'].append({
                'step': 'vlans_after',
                'success': True,
                'vlans_count': len(vlans_after),
                'vlans': vlans_after
            })
        except Exception as e:
            result['steps'].append({
                'step': 'vlans_after',
                'success': False,
                'error': str(e)
            })
        
        # Paso 4: Verificar si aparece en show vlan brief
        try:
            vlan_brief_output = telnet_manager.send_command("show vlan brief")
            contains_test_vlan = str(test_vlan_id) in vlan_brief_output
            result['steps'].append({
                'step': 'check_show_vlan_brief',
                'success': True,
                'contains_test_vlan': contains_test_vlan,
                'output': vlan_brief_output[:1000]  # Primeros 1000 chars
            })
        except Exception as e:
            result['steps'].append({
                'step': 'check_show_vlan_brief',
                'success': False,
                'error': str(e)
            })
        
        return jsonify(result)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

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
    
    return render_template('vlans.html', vlans=vlans_data, device_ip=session.get('device_ip'))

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

# =============================================
# ENDPOINTS ADICIONALES
# =============================================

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
        success = telnet_manager.create_vlan(vlan_id, vlan_name)
        if success:
            flash(f'VLAN {vlan_id} - {vlan_name} creada correctamente', 'success')
        else:
            flash(f'Error creando VLAN {vlan_id}', 'danger')
    except Exception as e:
        logger.error(f"Excepción al crear VLAN: {str(e)}")
        flash(f'Error inesperado creando VLAN: {str(e)}', 'danger')

    return redirect(url_for('vlans'))

@app.route('/api/debug-vlans-config')
def debug_vlans_config():
    """Debug endpoint para analizar VLANs en configuración"""
    if not telnet_manager or not telnet_manager.is_connected():
        return jsonify({'error': 'No conectado'}), 400
    
    try:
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
        'last_activity': getattr(telnet_manager, 'last_activity', None)
    })

@app.route('/backup')
def backup():
    """Exportar backup de la configuración"""
    if not session.get('connected'):
        return redirect(url_for('index'))
    
    try:
        config = telnet_manager.get_running_config()
        device_ip = session.get('device_ip')
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        backup_filename = f'backup_{device_ip}_{timestamp}.txt'
        backup_path = os.path.join('backups', backup_filename)
        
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

@app.context_processor
def utility_processor():
    """Inyectar funciones útiles en todos los templates"""
    return {
        'now': datetime.now,
        'connected': session.get('connected', False),
        'device_ip': session.get('device_ip', 'N/A')
    }

# =============================================
# PÁGINA DE PRUEBA MANUAL GRAPHQL
# =============================================

@app.route('/test-graphql-manual')
def test_graphql_manual():
    """Página de prueba manual de GraphQL"""
    try:
        from graphql_ariadne import schema
        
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
        
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Test GraphQL Manual</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 40px; }}
                .success {{ color: green; }}
                .error {{ color: red; }}
                pre {{ background: #f5f5f5; padding: 15px; border-radius: 5px; }}
            </style>
        </head>
        <body>
            <h1>Test GraphQL Manual</h1>
            
            <h2>Conexión al Switch:</h2>
            <p class="{'success' if telnet_manager and telnet_manager.is_connected() else 'error'}">
                {'✅ Conectado' if telnet_manager and telnet_manager.is_connected() else '❌ No conectado'}
            </p>
            
            <h2>Query GraphQL:</h2>
            <pre>{test_query['query']}</pre>
            
            <h2>Resultado:</h2>
            <p class="{'success' if success else 'error'}">
                {'✅ Éxito' if success else '❌ Error'}
            </p>
            
            <h3>Respuesta:</h3>
            <pre>{result}</pre>
            
            <h2>Enlaces:</h2>
            <ul>
                <li><a href="/graphql">GraphQL Explorer</a></li>
                <li><a href="/api/test-simple">Test Simple API</a></li>
                <li><a href="/api/test-graphql">Test GraphQL API</a></li>
                <li><a href="/dashboard">Dashboard Principal</a></li>
            </ul>
        </body>
        </html>
        """
        
        return html
        
    except Exception as e:
        return f"""
        <html>
        <body>
            <h1>Error en Test GraphQL</h1>
            <p style="color: red;">Error: {str(e)}</p>
            <a href="/dashboard">Volver al Dashboard</a>
        </body>
        </html>
        """, 500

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
    
    Endpoints disponibles:
    - GraphQL Explorer: http://localhost:5000/graphql
    - Test GraphQL Manual: http://localhost:5000/test-graphql-manual
    - Test Simple: http://localhost:5000/api/test-simple
    """)
    
    app.run(debug=True, host='0.0.0.0', port=5000)