import asyncio
import sys
import os

# CONFIGURACIÓN PARA WINDOWS (Crítico)
if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from monitor import ProMonitorCLI

app = FastAPI(title="MonitorAPI",
              description="Desarrollado por Cristian Omar Jiménez Sánchez")
monitors = {}

class MonitorRequest(BaseModel):
    url: str
    interval: int = 60

@app.post("/monitor/start")
async def start_monitor(req: MonitorRequest):
    if req.url in monitors:
        return {"status": "already running", "url": req.url}

    worker = ProMonitorCLI(req.url, req.interval)
    # Creamos la tarea de fondo
    task = asyncio.create_task(worker.start_monitoring())
    monitors[req.url] = {"worker": worker, "task": task}
    
    return {"status": "started", "url": req.url, "log_file": worker.log_file}

@app.post("/monitor/stop")
async def stop_monitor(req: MonitorRequest):
    url = req.url
    
    if url not in monitors:
        raise HTTPException(status_code=404, detail="El monitor no está en ejecución para esta URL")

    # 1. Cambiamos la bandera para que el bucle 'while self.running' termine
    monitors[url]["worker"].running = False
    
    # 2. Cancelamos la tarea de asyncio
    monitors[url]["task"].cancel()
    
    try:
        # Esperamos un momento a que la tarea procese la cancelación
        await monitors[url]["task"]
    except asyncio.CancelledError:
        # Es normal que lance esta excepción al cancelar
        pass

    # 3. Limpiamos el diccionario
    del monitors[url]

    return {"status": "stopped", "url": url}

@app.get("/monitor/logs")
async def get_logs(url: str):
    # Reconstruimos el nombre del archivo para leerlo
    safe_url = url.replace("://", "_").replace("/", "_").replace(".", "_")
    filename = f"monitor_avanzado_{safe_url}.txt"
    
    if not os.path.exists(filename):
        raise HTTPException(status_code=404, detail="Log no encontrado")
    
    with open(filename, "r", encoding="utf-8") as f:
        return {"log": f.read()}

@app.get("/monitor/status")
async def status():
    return {"running": list(monitors.keys())}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)