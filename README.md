# 🛡️ Monitor Avanzado de Sitios Web (API)

Este proyecto es una API robusta desarrollada con **FastAPI** diseñada para realizar monitoreo proactivo y forense de sitios web. A diferencia de los monitores tradicionales, esta herramienta utiliza **Playwright (Chromium)** para simular el comportamiento de un usuario real, permitiendo detectar errores que pasan desapercibidos por peticiones HTTP simples.

## 🚀 Características Principales

- **Simulación de Navegador Real:** Utiliza Playwright para renderizar JavaScript y validar que el sitio sea funcional, no solo que responda un código 200.
- **Detección de "Falsos Positivos":** Capacidad para detectar errores 500 ocultos detrás de estados 200 OK mediante análisis de contenido HTML.
- **Análisis de Infraestructura:**
    - Escaneo de puertos comunes (80, 443, 22, etc.).
    - Resolución DNS avanzada (registros A, MX, TXT).
    - Seguimiento de cambios de IP y huella digital (Hash) del certificado SSL.
- **Estrategia Anti-Caché:** Limpieza de cookies/sesiones en cada ciclo y uso de *Cache Busting* para forzar respuestas frescas del servidor.
- **Integración con n8n/Zabbix:** Diseñado para actuar como "sonda de validación" cuando un sistema de alertas externo detecta una caída.

## 🛠️ Arquitectura de Funcionamiento

El flujo de trabajo está optimizado para evitar el desfase de caché y garantizar la precisión de los datos:

1. **Recepción del Webhook:** Zabbix/n8n activan el monitor mediante una petición POST.
2. **Limpieza de Entorno:** El script limpia el contexto del navegador (cookies y permisos).
3. **Validación de Red:** Se verifica el DNS y los puertos para descartar problemas de infraestructura antes de la carga HTTP.
4. **Carga Forzada:** Se accede a la URL con un parámetro de tiempo dinámico (`?t=timestamp`) para saltar proxies y balanceadores.
5. **Inspección de Estado:** Se analiza el código de respuesta HTTP y el contenido renderizado.

### Flujo entre Zabbix, n8n y apiMonitor
<img width="1083" height="970" alt="mermaid-diagram" src="https://github.com/user-attachments/assets/a99fdd0d-c744-4ac7-b48c-7f9afd156f1b" />


## 📂 Estructura del Proyecto

* `app.py`: Servidor FastAPI que gestiona los endpoints y el ciclo de vida de las tareas asíncronas.
* `monitor.py`: Clase core `ProMonitorCLI` que contiene toda la lógica de inspección y el motor de Playwright.

## 🚦 Endpoints de la API

| Método | Endpoint | Descripción |
| :--- | :--- | :--- |
| `POST` | `/monitor/start` | Inicia un monitoreo persistente para una URL específica. |
| `POST` | `/monitor/stop` | Detiene y limpia la tarea de monitoreo de una URL. |
| `GET` | `/monitor/status` | Lista todas las URLs que están siendo monitoreadas actualmente. |
| `GET` | `/monitor/logs` | Recupera el historial detallado de eventos de una URL. |

## 💻 Instalación y Uso

### Requisitos
- Python 3.10+
- Playwright y sus navegadores dependientes.

### Configuración
```bash
# Instalar dependencias
pip install fastapi uvicorn playwright dnspython requests

# Instalar navegadores de Playwright
playwright install chromium
```
