import asyncio
import socket
import ssl
import hashlib
import os
from urllib.parse import urlparse
from playwright.async_api import async_playwright
import datetime
import logging
import dns.resolver

class ProMonitorCLI:
    def __init__(self, url, interval=60):
        self.url = url
        self.interval = interval
        self.running = True
        self.estado_previo = {"ips": None, "cert_hash": None}
        
        # Generar nombre de archivo basado en la URL
        safe_url = url.replace("://", "_").replace("/", "_").replace(".", "_").replace(":", "_")
        self.log_file = f"monitor_avanzado_{safe_url}.txt"

        # Configuración de LOG local para esta instancia
        self.logger = logging.getLogger(safe_url)
        self.logger.setLevel(logging.INFO)
        # Evitar duplicados si se reinicia el monitor
        if not self.logger.handlers:
            handler = logging.FileHandler(self.log_file, encoding='utf-8')
            handler.setFormatter(logging.Formatter("%(asctime)s - %(levelname)s - %(message)s"))
            self.logger.addHandler(handler)

    def resolver_dns_avanzado(self, dominio):
        tipos = ["A", "AAAA", "MX", "NS", "TXT"]
        resultados = {}
        for tipo in tipos:
            try:
                answers = dns.resolver.resolve(dominio, tipo)
                resultados[tipo] = [r.to_text() for r in answers]
            except:
                resultados[tipo] = []
        self.logger.info(f"[DNS AVANZADO] {resultados}")
        return resultados

    def obtener_certificado(self, dominio):
        try:
            ctx = ssl.create_default_context()
            with socket.create_connection((dominio, 443), timeout=5) as s:
                with ctx.wrap_socket(s, server_hostname=dominio) as ssock:
                    cert = ssock.getpeercert(binary_form=True)
                    cert_dict = ssock.getpeercert()
                    cert_hash = hashlib.sha256(cert).hexdigest()
                    expira = cert_dict.get("notAfter", "N/A")
                    self.logger.info(f"[SSL] Expira: {expira}")
                    self.logger.info(f"[SSL HASH] {cert_hash}")
                    return cert_hash
        except Exception as e:
            self.logger.error(f"[SSL ERROR] {e}")
            return None

    def escanear_puertos(self, dominio, puertos=[80, 443, 22, 25, 3306, 8080]):
        abiertos = []
        for puerto in puertos:
            s = socket.socket()
            s.settimeout(1)
            try:
                s.connect((dominio, puerto))
                abiertos.append(puerto)
            except: pass
            finally: s.close()
        self.logger.info(f"[PUERTOS ABIERTOS] {abiertos}")
        return abiertos

    def detectar_tecnologias(self, headers, html):
        tecnologias = []
        server = headers.get("server", "").lower()
        if "nginx" in server: tecnologias.append("Nginx")
        if "apache" in server: tecnologias.append("Apache")
        if "iis" in server: tecnologias.append("IIS")
        if "wp-content" in html: tecnologias.append("WordPress")
        if "react" in html.lower(): tecnologias.append("React")
        if "angular" in html.lower(): tecnologias.append("Angular")
        self.logger.info(f"[TECNOLOGIAS] {tecnologias}")
        return tecnologias

    def verificar_headers_seguridad(self, headers):
        importantes = ["strict-transport-security", "content-security-policy", "x-frame-options", "x-content-type-options", "referrer-policy"]
        faltantes = [h for h in importantes if h not in headers]
        self.logger.info(f"[HEADERS FALTANTES] {faltantes}")
        return faltantes

    async def start_monitoring(self):
        dominio = urlparse(self.url).hostname
        self.logger.info(f"Iniciando Monitoreo Avanzado en {self.url}")

        import sys
        if getattr(sys, 'frozen', False):
            os.environ["PLAYWRIGHT_BROWSERS_PATH"] = os.path.join(sys._MEIPASS, "pw-browsers")
        else:
            os.environ["PLAYWRIGHT_BROWSERS_PATH"] = os.path.abspath("pw-browsers")

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context()
            page = await context.new_page()

            # Callbacks de Playwright
            page.on("request", lambda request: self.logger.info(f"[REQUEST] {request.method} {request.url}"))
            
            async def log_response(response):
                try:
                    server_addr = await response.server_addr()
                    ip = server_addr["ipAddress"] if server_addr else "N/A"
                except: ip = "N/A"
                self.logger.info(f"[RESPONSE] {response.status} {response.url} IP: {ip}")
            
            page.on("response", log_response)

            while self.running:
                self.logger.info("========================================")
                self.logger.info("Nueva verificación")

                #Limpiar chache de los sitios
                await context.clear_cookies()
                await context.clear_permissions()

                dns_info = self.resolver_dns_avanzado(dominio)
                ips_actuales = dns_info.get("A", [])
                if self.estado_previo["ips"] is not None and self.estado_previo["ips"] != ips_actuales:
                    self.logger.warning("CAMBIO DE IP DETECTADO")
                self.estado_previo["ips"] = ips_actuales

                cert_hash = self.obtener_certificado(dominio)
                if self.estado_previo["cert_hash"] is not None and self.estado_previo["cert_hash"] != cert_hash:
                    self.logger.warning("CAMBIO DE CERTIFICADO DETECTADO")
                self.estado_previo["cert_hash"] = cert_hash

                self.escanear_puertos(dominio)

                try:
                    inicio = datetime.datetime.now()
                    response = await page.goto(self.url, timeout=30000, wait_until="networkidle")
                    await page.wait_for_load_state("networkidle")
                    fin = datetime.datetime.now()
                    tiempo_carga = (fin - inicio).total_seconds()

                    self.logger.info(f"[TIEMPO DE CARGA] {tiempo_carga}s")

                    if response:
                        self.logger.info(f"[STATUS] {response.status}")
                        headers = response.headers
                        self.verificar_headers_seguridad(headers)
                        if response.status >= 500:
                            self.logger.error(f"[ALERTA CRÍTICA] El sitio devolvió un error de servidor: {response.status}")
                        elif response.status >= 400:
                            self.logger.warning(f"[ERROR CLIENTE] El sitio devolvió: {response.status}")
                        try:
                            html = await page.content()
                            self.detectar_tecnologias(headers, html)
                        except Exception as e:
                            self.logger.warning(f"[HTML WARNING] No se pudo obtener contenido: {e}")
                except Exception as e:
                    self.logger.error(f"[ERROR PRINCIPAL] {e}")

                # Espera asíncrona controlada para poder detener el monitor
                for _ in range(self.interval):
                    if not self.running: break
                    await asyncio.sleep(1)
            
            await browser.close()