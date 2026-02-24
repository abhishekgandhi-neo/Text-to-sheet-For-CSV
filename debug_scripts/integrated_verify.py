import asyncio
import json
import logging
import os
import subprocess
import time
import websockets
import sys

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_websocket_cycle():
    # Start the server
    server_process = subprocess.Popen(
        [sys.executable, "src/server.py"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )
    
    # Wait for server to start
    time.sleep(5)
    
    uri = "ws://localhost:5000/ws"
    try:
        async with websockets.connect(uri) as websocket:
            # Receive initial sheet update
            init_msg = await websocket.recv()
            logger.info(f"Received initial msg: {init_msg[:100]}...")
            
            # Send query
            query = "Add 1000 to Alice's Salary and verify the new amount."
            payload = {"type": "chat_message", "query": query}
            await websocket.send(json.dumps(payload))
            logger.info(f"Sent query: {query}")
            
            received_status = False
            received_done = False
            full_response = ""
            
            while not received_done:
                try:
                    resp = await asyncio.wait_for(websocket.recv(), timeout=60)
                    msg = json.loads(resp)
                    msg_type = msg.get("type")
                    
                    if msg_type == "status":
                        logger.info(f"[STATUS] {msg.get('content')}")
                        received_status = True
                    elif msg_type == "chat_response":
                        full_response += msg.get("content", "")
                        if msg.get("done"):
                            received_done = True
                            logger.info("Received final response.")
                    elif msg_type == "sheet_update":
                        logger.info("Sheet updated.")
                except asyncio.TimeoutError:
                    logger.error("Timeout waiting for response")
                    break
            
            # Basic assertions
            if received_status and received_done:
                print("\nSUCCESS: Verified full cycle (Status -> Response).")
                print(f"Final response summary: {full_response[:200]}...")
            else:
                print(f"\nFAILURE: Verification incomplete. Status? {received_status}, Done? {received_done}")

    except Exception as e:
        print(f"\nCONNECTION ERROR: {e}")
    finally:
        server_process.terminate()
        server_process.wait()

if __name__ == "__main__":
    asyncio.run(test_websocket_cycle())
