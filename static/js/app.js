/**
 * JavaScript principal para Cisco Telnet Management App
 * Maneja interacciones del frontend y comunicación con GraphQL
 */

// Variables globales
let connectionStatus = false;
let deviceIP = null;
let refreshInterval = null;

// Inicializar la aplicación cuando el DOM esté listo
document.addEventListener('DOMContentLoaded', function() {
    initializeApp();
});

/**
 * Inicializar la aplicación
 */
function initializeApp() {
    console.log('🚀 Cisco Telnet Management App - Inicializando...');
    
    // Verificar estado de conexión
    checkConnectionStatus();
    
    // Configurar intervalos de actualización
    setupAutoRefresh();
    
    // Configurar listeners de eventos
    setupEventListeners();
    
    // Inicializar componentes de Bootstrap
    initializeBootstrap();
    
    console.log('✅ Aplicación inicializada correctamente');
}

/**
 * Verificar estado de conexión actual
 */
function checkConnectionStatus() {
    fetch('/status')
        .then(response => response.json())
        .then(data => {
            connectionStatus = data.connected;
            deviceIP = data.device_ip;
            updateConnectionUI(data);
        })
        .catch(error => {
            console.warn('Error verificando estado de conexión:', error);
            connectionStatus = false;
        });
}

/**
 * Actualizar interfaz según estado de conexión
 */
function updateConnectionUI(status) {
    const connectionIndicators = document.querySelectorAll('.connection-status');
    
    connectionIndicators.forEach(indicator => {
        if (status.connected) {
            indicator.classList.remove('disconnected');
            indicator.classList.add('connected');
        } else {
            indicator.classList.remove('connected');
            indicator.classList.add('disconnected');
        }
    });
}

/**
 * Configurar actualización automática
 */
function setupAutoRefresh() {
    if (refreshInterval) {
        clearInterval(refreshInterval);
    }
    
    // Verificar conexión cada 30 segundos
    refreshInterval = setInterval(() => {
        if (connectionStatus) {
            checkConnectionStatus();
        }
    }, 30000);
}

/**
 * Configurar listeners de eventos globales
 */
function setupEventListeners() {
    // Listener para teclas de acceso rápido
    document.addEventListener('keydown', function(e) {
        // Ctrl + R: Actualizar página
        if (e.ctrlKey && e.key === 'r') {
            e.preventDefault();
            refreshCurrentPage();
        }
        
        // Escape: Cerrar modales
        if (e.key === 'Escape') {
            closeAllModals();
        }
    });
    
    // Listener para enlaces externos
    document.addEventListener('click', function(e) {
        if (e.target.matches('a[target="_blank"]')) {
            // Añadir tracking o lógica adicional si es necesario
            console.log('Abriendo enlace externo:', e.target.href);
        }
    });
}

/**
 * Inicializar componentes de Bootstrap
 */
function initializeBootstrap() {
    // Inicializar tooltips
    const tooltips = document.querySelectorAll('[data-bs-toggle="tooltip"]');
    tooltips.forEach(el => new bootstrap.Tooltip(el));
    
    // Inicializar popovers
    const popovers = document.querySelectorAll('[data-bs-toggle="popover"]');
    popovers.forEach(el => new bootstrap.Popover(el));
}

/**
 * Utilidades para notificaciones Toast
 */
class ToastManager {
    static show(message, type = 'info', duration = 4000) {
        const toast = this.create(message, type);
        document.body.appendChild(toast);
        
        // Auto-remover
        setTimeout(() => {
            if (toast.parentNode) {
                toast.parentNode.removeChild(toast);
            }
        }, duration);
        
        return toast;
    }
    
    static create(message, type) {
        const alertClass = {
            'success': 'alert-success',
            'danger': 'alert-danger',
            'warning': 'alert-warning',
            'info': 'alert-info'
        }[type] || 'alert-info';
        
        const iconClass = {
            'success': 'bi-check-circle',
            'danger': 'bi-x-circle',
            'warning': 'bi-exclamation-triangle',
            'info': 'bi-info-circle'
        }[type] || 'bi-info-circle';
        
        const toast = document.createElement('div');
        toast.className = `alert ${alertClass} alert-dismissible fade show position-fixed shadow-lg`;
        toast.style.cssText = 'top: 20px; right: 20px; z-index: 9999; min-width: 350px; max-width: 500px;';
        toast.innerHTML = `
            <i class="bi ${iconClass} me-2"></i>
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;
        
        return toast;
    }
}

/**
 * Clase para manejar operaciones GraphQL
 */
class GraphQLClient {
    static async query(query, variables = {}) {
        try {
            const response = await fetch('/graphql', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ query, variables })
            });
            
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            
            const data = await response.json();
            
            if (data.errors) {
                throw new Error(data.errors[0].message);
            }
            
            return data.data;
        } catch (error) {
            console.error('GraphQL Error:', error);
            ToastManager.show(`Error GraphQL: ${error.message}`, 'danger');
            throw error;
        }
    }
    
    static async mutation(mutation, variables = {}) {
        return this.query(mutation, variables);
    }
}

/**
 * Funciones utilitarias globales
 */
function refreshCurrentPage() {
    ToastManager.show('Actualizando página...', 'info', 1000);
    setTimeout(() => {
        window.location.reload();
    }, 500);
}

function closeAllModals() {
    const modals = document.querySelectorAll('.modal.show');
    modals.forEach(modal => {
        const bsModal = bootstrap.Modal.getInstance(modal);
        if (bsModal) {
            bsModal.hide();
        }
    });
}

function formatBytes(bytes) {
    if (bytes === 0) return '0 Bytes';
    
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB', 'TB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

function formatUptime(uptime) {
    // Parsear uptime del formato Cisco (ej: "1 day, 2 hours, 30 minutes")
    if (!uptime || uptime === 'Unknown') return 'N/A';
    return uptime;
}

function validateIPAddress(ip) {
    const regex = /^(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)$/;
    return regex.test(ip);
}

function sanitizeInput(input) {
    const div = document.createElement('div');
    div.textContent = input;
    return div.innerHTML;
}

/**
 * Funciones específicas para gestión de dispositivos
 */
function connectToDevice(ip, username, password) {
    return new Promise((resolve, reject) => {
        ToastManager.show(`Conectando a ${ip}...`, 'info');
        
        // Simular proceso de conexión
        setTimeout(() => {
            if (validateIPAddress(ip)) {
                connectionStatus = true;
                deviceIP = ip;
                ToastManager.show(`Conectado exitosamente a ${ip}`, 'success');
                resolve({ success: true, ip });
            } else {
                ToastManager.show('IP address inválida', 'danger');
                reject(new Error('Invalid IP'));
            }
        }, 2000);
    });
}

function disconnectFromDevice() {
    return new Promise((resolve) => {
        ToastManager.show('Desconectando...', 'info');
        
        setTimeout(() => {
            connectionStatus = false;
            deviceIP = null;
            ToastManager.show('Desconectado exitosamente', 'info');
            resolve({ success: true });
        }, 1000);
    });
}

/**
 * Funciones para exportar datos
 */
function exportTableAsCSV(tableId, filename) {
    const table = document.getElementById(tableId);
    if (!table) {
        ToastManager.show('Tabla no encontrada', 'danger');
        return;
    }
    
    let csv = '';
    const rows = table.querySelectorAll('tr');
    
    rows.forEach(row => {
        const cols = row.querySelectorAll('td, th');
        const rowData = [];
        cols.forEach(col => {
            rowData.push('"' + col.textContent.replace(/"/g, '""') + '"');
        });
        csv += rowData.join(',') + '\n';
    });
    
    downloadAsFile(csv, filename + '.csv', 'text/csv');
}

function downloadAsFile(content, filename, mimeType) {
    const blob = new Blob([content], { type: mimeType });
    const url = URL.createObjectURL(blob);
    
    const link = document.createElement('a');
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    
    URL.revokeObjectURL(url);
    ToastManager.show(`Archivo ${filename} descargado`, 'success');
}

/**
 * Funciones para manejo de formularios
 */
function validateForm(formElement) {
    const inputs = formElement.querySelectorAll('input[required], select[required]');
    let isValid = true;
    
    inputs.forEach(input => {
        if (!input.value.trim()) {
            input.classList.add('is-invalid');
            isValid = false;
        } else {
            input.classList.remove('is-invalid');
            input.classList.add('is-valid');
        }
    });
    
    return isValid;
}

function resetForm(formElement) {
    formElement.reset();
    formElement.querySelectorAll('.is-valid, .is-invalid').forEach(el => {
        el.classList.remove('is-valid', 'is-invalid');
    });
}

/**
 * Funciones de monitoreo y estadísticas
 */
function startPerformanceMonitoring() {
    // Monitor de performance básico
    setInterval(() => {
        const memoryInfo = performance.memory;
        if (memoryInfo && memoryInfo.usedJSHeapSize > 50000000) { // 50MB
            console.warn('Alto uso de memoria detectado:', formatBytes(memoryInfo.usedJSHeapSize));
        }
    }, 60000); // Cada minuto
}

/**
 * Funciones de accesibilidad
 */
function setupAccessibilityFeatures() {
    // Navegación por teclado mejorada
    document.addEventListener('keydown', function(e) {
        if (e.key === 'Tab') {
            document.body.classList.add('keyboard-navigation');
        }
    });
    
    document.addEventListener('mousedown', function() {
        document.body.classList.remove('keyboard-navigation');
    });
    
    // Anuncios para lectores de pantalla
    const announceToScreenReader = (message) => {
        const announcement = document.createElement('div');
        announcement.setAttribute('aria-live', 'polite');
        announcement.setAttribute('aria-atomic', 'true');
        announcement.className = 'sr-only';
        announcement.textContent = message;
        
        document.body.appendChild(announcement);
        
        setTimeout(() => {
            document.body.removeChild(announcement);
        }, 1000);
    };
    
    // Exponer función globalmente
    window.announceToScreenReader = announceToScreenReader;
}

/**
 * Debug y desarrollo
 */
function enableDebugMode() {
    if (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1') {
        console.log('🔧 Modo debug activado');
        
        // Añadir información de debug a la consola
        console.log('Estado de conexión:', connectionStatus);
        console.log('IP del dispositivo:', deviceIP);
        
        // Exponer funciones útiles para debug
        window.debugInfo = {
            connectionStatus,
            deviceIP,
            ToastManager,
            GraphQLClient
        };
    }
}

/**
 * Inicializar características adicionales
 */
function initializeAdvancedFeatures() {
    setupAccessibilityFeatures();
    startPerformanceMonitoring();
    enableDebugMode();
}

// Inicializar características avanzadas cuando la aplicación esté lista
document.addEventListener('DOMContentLoaded', function() {
    setTimeout(initializeAdvancedFeatures, 1000);
});

// Exponer funciones útiles globalmente
window.CiscoApp = {
    ToastManager,
    GraphQLClient,
    connectToDevice,
    disconnectFromDevice,
    validateIPAddress,
    sanitizeInput,
    exportTableAsCSV,
    refreshCurrentPage
};

// Manejo de errores globales
window.addEventListener('error', function(e) {
    console.error('Error global capturado:', e.error);
    ToastManager.show('Error inesperado en la aplicación', 'danger');
});

window.addEventListener('unhandledrejection', function(e) {
    console.error('Promise rechazada sin manejar:', e.reason);
    ToastManager.show('Error de conexión o procesamiento', 'warning');
});

console.log('📡 Cisco Telnet Management App - JavaScript cargado correctamente');