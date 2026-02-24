import asyncio
import json
import logging
import os
import sys

import pandas as pd
from dotenv import find_dotenv, load_dotenv
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src.engine import SheetAgentEngine

logging.basicConfig(level=logging.INFO, stream=sys.stdout, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

load_dotenv(find_dotenv())

app = FastAPI()

# Auto-shutdown pattern (5 min)
async def shutdown_timer():
    await asyncio.sleep(300)
    logger.info("Auto-shutting down server...")
    os._exit(0)

@app.on_event("startup")
async def startup_event():
    asyncio.create_task(shutdown_timer())

templates = Jinja2Templates(directory="src/templates")
engine = SheetAgentEngine()
DEFAULT_SHEET = r"c:\Neo_Company_work\project_neo_11\queryToExcel\data\sample.csv"

def save_df():
    if engine.df is not None:
        try:
            engine.df.to_csv(DEFAULT_SHEET, index=False)
            logger.info("Saved CSV.")
        except Exception as e:
            logger.error(f"Save failed: {e}")

if os.path.exists(DEFAULT_SHEET):
    engine.load_sheet(DEFAULT_SHEET)

class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []
    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except:
                pass

manager = ConnectionManager()

def serialize_df(df):
    if df is None: return []
    return json.loads(df.fillna("").replace([float('inf'), float('-inf')], "").to_json(orient="records"))

@app.get("/", response_class=HTMLResponse)
async def get_index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    if engine.df is not None:
        await websocket.send_json({"type": "sheet_update", "data": serialize_df(engine.df)})

    async def status_updater(content: str):
        try:
            await websocket.send_json({"type": "status", "content": content})
        except:
            pass

    try:
        while True:
            data = await websocket.receive_json()
            msg_type = data.get("type")

            if msg_type == "edit_cell":
                p = data.get("data")
                if engine.df is not None and p:
                    row_idx, col_name, value = int(p["row"]), p["col"], p["value"]
                    curr = engine.df.at[row_idx, col_name]
                    try:
                        if isinstance(curr, (int, float)): value = type(curr)(value)
                    except: pass
                    engine.df.at[row_idx, col_name] = value
                    save_df()
                    await manager.broadcast({"type": "sheet_update", "data": serialize_df(engine.df)})

            elif msg_type == "chat_message":
                query = data.get("query")
                try:
                    # execute_query is now async
                    result, updated = await engine.execute_query(query, status_callback=status_updater)

                    if isinstance(result, str):
                        await websocket.send_json({
                            "type": "chat_response", 
                            "content": result, 
                            "done": True
                        })
                        if updated:
                            save_df()
                            await manager.broadcast({"type": "sheet_update", "data": serialize_df(engine.df)})
                    else:
                        # For streaming LLM responses (which is still a generator from to_thread)
                        # We need to handle the generator in a thread if it's blocking
                        def process_generator(gen):
                            for chunk in gen:
                                if hasattr(chunk, 'choices') and chunk.choices[0].delta.content:
                                    yield chunk.choices[0].delta.content

                        for content in await asyncio.to_thread(lambda: list(process_generator(result))):
                             await websocket.send_json({
                                "type": "chat_response",
                                "content": content,
                                "done": False,
                            })
                        
                        await websocket.send_json({"type": "chat_response", "content": "", "done": True})
                        if updated:
                            save_df()
                            await manager.broadcast({"type": "sheet_update", "data": serialize_df(engine.df)})
                            
                except Exception as e:
                    logger.error(f"Query error: {e}")
                    await websocket.send_json({"type": "chat_response", "content": f"Error: {str(e)}", "done": True})

    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"WS Error: {e}")
        manager.disconnect(websocket)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)
