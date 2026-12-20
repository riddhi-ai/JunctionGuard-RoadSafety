"""Trusted lab LAN only. Optional certificate and key for browser GPS."""
import argparse, os, socket
import uvicorn
p=argparse.ArgumentParser()
p.add_argument("--port",type=int,default=8000);p.add_argument("--cert");p.add_argument("--keyfile");p.add_argument("--local-only",action="store_true")
a=p.parse_args()
if bool(a.cert)!=bool(a.keyfile): p.error("Provide both --cert and --keyfile")
from software.main import app,KEY
scheme="https" if a.cert else "http"
print("\nJUNCTION GUARD 4.1 — CONTROLLED RESEARCH DEMO")
print(f"Dashboard: {scheme}://localhost:{a.port}")
try:
    ips=socket.gethostbyname_ex(socket.gethostname())[2]
    for ip in ips:
        if not ip.startswith("127."): print(f"Phone: {scheme}://{ip}:{a.port}/vehicle")
except OSError: pass
print("Lab session key:",KEY)
print("Use the key on each device. Trusted LAN only; no port forwarding.")
uvicorn.run(app,host="127.0.0.1" if a.local_only else "0.0.0.0",port=a.port,ssl_certfile=a.cert,ssl_keyfile=a.keyfile)
