"""Lab USB protocol v2. Board retains independent conservative warnings."""
import argparse,json,time,urllib.request,urllib.error,uuid
import serial
p=argparse.ArgumentParser()
p.add_argument("--port",required=True);p.add_argument("--key",required=True)
p.add_argument("--url",default="http://127.0.0.1:8000")
p.add_argument("--baud",type=int,default=115200)
p.add_argument("--scale",type=float,default=1.0,help="Calibrated road-equivalent metres/tabletop metre")
a=p.parse_args()
if not 0<a.scale<=100:p.error("scale must be in (0,100]")
if not a.url.startswith(("http://127.0.0.1:","http://localhost:","https://localhost:","https://127.0.0.1:")):p.error("Bridge is restricted to local lab server")
levels={"IDLE":"0","CAUTION":"1","WARN":"2","FAULT":"3"}
def post(path,body):
    req=urllib.request.Request(a.url.rstrip("/")+path,data=json.dumps(body).encode(),headers={"Content-Type":"application/json","X-JG-Key":a.key})
    with urllib.request.urlopen(req,timeout=.65) as r:return json.load(r)
with serial.Serial(a.port,a.baud,timeout=.2,write_timeout=.3) as ser:
    print("Connected",a.port,"| close Arduino Serial Monitor first.")
    last=0; board_stamp=0; telemetry={}
    try:
        while True:
            raw=ser.readline()
            if raw:
                try:
                    d=json.loads(raw.decode())
                    if d.get("type")=="heartbeat":
                        if d.get("protocol")!=2: raise ValueError("Firmware protocol mismatch")
                        telemetry={k:d[k] for k in ("occupied","fault","sensors","displays","directions")}
                        board_stamp=time.monotonic()
                    elif d.get("type")=="vehicle" and d.get("direction")=="IN":
                        event={"id":"S-"+uuid.uuid4().hex[:10],"approach":d["approach"],"speed":float(d["speed"])*a.scale,"distance":float(d["distance"])*a.scale}
                        post("/api/sensor",event);print("Accepted",event)
                except (ValueError,KeyError,urllib.error.URLError) as e:print("Rejected:",e)
            if time.monotonic()-last>=.5:
                last=time.monotonic()
                try:
                    if last-board_stamp>2:raise RuntimeError("Board heartbeat missing")
                    response=post("/api/hardware/heartbeat",telemetry)
                    command="".join(levels[response["displays"][side]] for side in ("W","E","S"))
                except Exception as e:command="333";print("Bridge fault:",e)
                ser.write(("CMD "+command+"\n").encode())
    except KeyboardInterrupt:
        ser.write(b"CMD 333\n")
