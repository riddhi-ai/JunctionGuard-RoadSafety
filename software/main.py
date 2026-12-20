"""Run: python -m uvicorn software.main:app --host 0.0.0.0 --port 8000
Trusted LAN demonstration only; use HTTPS for real GPS. No remote public exposure.
"""
import os, time, math, secrets, threading, csv, io, re
from dataclasses import asdict
from pathlib import Path
from fastapi import FastAPI, HTTPException, Header, Depends
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from .roadside import APPROACHES, LEVELS, display_commands, sensor_rows, demo_mask
from .prediction import Track, TYPES, HEADINGS, conflicts, interval, gps_to_approach, stopping_distance, advisory_speed, ZONE

ROOT=Path(__file__).resolve().parents[1]
DEMO_ONLY=os.environ.get("JG_DEMO_ONLY")=="1" or bool(os.environ.get("RAILWAY_ENVIRONMENT"))
KEY=os.environ.get("JG_KEY") or secrets.token_urlsafe(24)
if DEMO_ONLY and not os.environ.get("JG_KEY"): raise RuntimeError("Set a private JG_KEY for cloud simulation")
# Authentication is a small shared lab-session key; not production device identity.
def auth(x_jg_key: str=Header(default="")):
    if not secrets.compare_digest(x_jg_key,KEY): raise HTTPException(401,"Invalid lab session key")
app=FastAPI(title="Junction Guard 4.1",description="Laboratory prototype. Not public-road guidance.")
app.mount("/static",StaticFiles(directory=ROOT/"web"),name="static")
lock=threading.RLock()
def clock(): return time.monotonic()
# Frozen simulated time can be paused. Real telemetry always uses monotonic clock.
FLEET=[
 ("JG-001","car","W",60,80),("JG-002","tractor","S",6,12),
 ("JG-003","truck","E",115,55),("JG-004","motorcycle","W",115,46),
 ("JG-005","bus","S",52,25),("JG-006","auto","E",185,36),
 ("JG-007","bicycle","S",85,15),("JG-008","ambulance","W",185,65),
 ("JG-009","van","E",238,45),("JG-010","pedestrian","S",35,4)]
state={"mode":"demo","running":False,"elapsed":0.0,"started":0.0,"scenario":"mixed",
       "factor":1.0,"margin":.5,"surface":"Dry","origin":None,"tracks":{},
       "heartbeat":None,"occupied":False,"sensor_fault":False,"events":[],
       "active":{},"seen":{},"acks":{},"learning":[],"rejected":{},"generation":0,"sensor_mask":None,"board_levels":None,"directions":None,"demo_fault":False}
SCENARIOS={
 "mixed":FLEET,
 "conflict":FLEET[:2],
 "separated":[("JG-001","car","W",140,30),("JG-002","tractor","S",3,30)],
 "heavy":[x for x in FLEET if x[1] in ("truck","bus","tractor","van")],
}
def elapsed():
    return min(45.0,state["elapsed"]+ (clock()-state["started"] if state["running"] else 0))
def clear_runtime():
    state["tracks"]={};state["active"]={};state["acks"]={};state["seen"]={};state["rejected"]={}
    state.update(heartbeat=None,occupied=False,sensor_fault=False,running=False,elapsed=0.0,sensor_mask=None,board_levels=None,directions=None,demo_fault=False)
    state["generation"]+=1
def add_event(data):
    state["events"].append({"at":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()),**data})
    state["events"]=state["events"][-3000:]
def track_for_demo(t):
    extra=[]
    for id,kind,side,d,kph in SCENARIOS[state["scenario"]]:
        v=kph/3.6; dt=d-v*t
        if dt >= -(ZONE+TYPES[kind])*state["factor"]-35:
            extra.append(Track(id,kind,side,dt,v,.3,t,"SIMULATED",HEADINGS[side]))
    return extra
def finite(v): return round(v,2) if math.isfinite(v) else None
def snapshot():
    with lock:
        real=clock();
        for table in ("seen","rejected"):
            for key, at in list(state[table].items()):
                if real-at>90: state[table].pop(key,None)
        t=elapsed() if state["mode"]=="demo" else real
        if state["mode"]=="demo" and t>=45: state["running"]=False;state["elapsed"]=45
        tracks=track_for_demo(t) if state["mode"]=="demo" else list(state["tracks"].values())
        # Source-specific TTL: phone telemetry must remain fresh. Sensor estimates
        # may extend over a calculated approach, but are invalid if heartbeat stale.
        hardware_online=state["heartbeat"] is not None and real-state["heartbeat"]<3
        # Bound memory and remove old tracks, but keep stale observations long enough to diagnose loss.
        if state["mode"]!="demo":
            for k,tr in list(state["tracks"].items()):
                if real-tr.stamp>90: state["tracks"].pop(k,None)
            tracks=list(state["tracks"].values())
        fresh=[x for x in tracks if x.source=="SIMULATED" or
               (x.source=="GPS" and real-x.stamp<3) or
               (x.source=="SENSOR" and hardware_online and real-x.stamp<min(45,(max(0,x.distance)+ZONE+TYPES[x.kind])/max(x.speed,.15)+2))]
        fids={x.id for x in fresh}
        pairs=conflicts(fresh,t,state["factor"],state["margin"])
        hazards=set()
        pairkeys=set()
        for p in pairs:
            key="|".join(p["vehicles"])
            pairkeys.add(key)
            if key not in state["active"] or state["active"][key]["risk"]!=p["risk"]:
                event={"event_id":secrets.token_hex(6),"created":real,**p}
                state["active"][key]=event
                add_event({"event_id":event["event_id"],"type":"conflict", "vehicles":key,"risk":p["risk"],"source":state["mode"]})
            p["event_id"]=state["active"][key]["event_id"];hazards.update(p["vehicles"])
        for key in list(state["active"]):
            if key not in pairkeys: del state["active"][key]
        rows=[]
        mu={"Dry":.7,"Wet":.4,"Low friction":.25}[state["surface"]]
        for x in tracks:
            a=interval(x,t,state["factor"],state["margin"]) if x.id in fids else None
            d=x.distance-x.speed*max(0,t-x.stamp)
            pairs_for=[p for p in pairs if x.id in p["vehicles"]]
            risk=("HIGH" if any(p["risk"]=="HIGH" for p in pairs_for) else "MODERATE" if pairs_for else
                  "UNKNOWN" if x.id not in fids or x.speed<.15 else "LOW")
            rows.append({"id":x.id,"kind":x.kind,"approach":x.approach,"source":x.source,
                         "distance":round(d,2),"speed_kmh":round(x.speed*3.6,1),"accuracy_m":x.accuracy,
                         "fresh":x.id in fids,"risk":risk,"entry":finite(a[0]) if a else None,
                         "exit":finite(a[1]) if a else None,"uncertainty":finite(a[2]) if a else None,
                         "stopping_margin":round(d-stopping_distance(x.speed,mu),1),
                         "model_bound_kmh":round(min(x.speed,advisory_speed(max(0,d-5),mu))*3.6,1),
                         "connected":real-state["seen"].get(x.id,-1e9)<3,
                         "events":[{"event_id":p["event_id"],"other":[i for i in p["vehicles"] if i!=x.id][0],
                                    "risk":p["risk"],"ack":(x.id,p["event_id"]) in state["acks"]} for p in pairs_for]})
        fault=state["mode"]=="live" and (not hardware_online or state["sensor_fault"] or state["occupied"] or any(real-at<10 for at in state["rejected"].values()) or any(not r["fresh"] or r["risk"]=="UNKNOWN" for r in rows))
        board_occupied=state["mode"]=="live" and state["occupied"]
        fault=bool(fault or (state["mode"]=="demo" and state["demo_fault"]))
        displays=display_commands(rows,pairs,fault,board_occupied)
        mask=demo_mask(rows) if state["mode"]=="demo" else state["sensor_mask"]
        sensors=sensor_rows(mask or 0, state["mode"]=="demo" or (hardware_online and mask is not None and not state["sensor_fault"]),state["mode"]=="demo")
        warning="WARN" if pairs or (state["mode"]=="live" and state["occupied"]) else "FAULT" if fault else "IDLE"
        return {"mode":state["mode"],"scenario":state["scenario"],"elapsed":round(t,2) if state["mode"]=="demo" else None,
                "running":state["running"],"vehicles":rows,"pairs":pairs,"surface":state["surface"],
                "factor":state["factor"],"margin":state["margin"],"hardware_online":hardware_online,"sensor_fault":fault,
                "roadside":warning,"acks":sum(1 for p in pairs for id in p["vehicles"] if (id,p["event_id"]) in state["acks"]),
                "sensors":sensors,"displays":displays,"board_displays":state["board_levels"] if hardware_online else None,"directions":state["directions"] if hardware_online else None,"demo_only":DEMO_ONLY,"demo_fault":state["demo_fault"],"events":len(state["events"]),"learning":state["learning"],"origin_configured":state["origin"] is not None}

class Settings(BaseModel):
    demo_fault: bool|None=None
    mode: str|None=None
    scenario: str|None=None
    command: str|None=None
    surface: str|None=None
    margin: float|None=Field(default=None,ge=0,le=2)
    lat: float|None=Field(default=None,ge=-85,le=85)
    lon: float|None=Field(default=None,ge=-180,le=180)
class GPS(BaseModel):
    id: str=Field(pattern=r"^[A-Za-z0-9_-]{1,30}$")
    kind: str
    lat: float=Field(ge=-85,le=85)
    lon: float=Field(ge=-180,le=180)
    accuracy: float=Field(ge=0,le=1000)
    speed: float|None=Field(default=None,ge=0,le=60)
    heading: float|None=Field(default=None,ge=0,lt=360)
    timestamp: float # Unix seconds, device clock; reject stale/future
class Sensor(BaseModel):
    id: str=Field(pattern=r"^[A-Za-z0-9_-]{1,30}$")
    approach: str
    speed: float=Field(ge=.15,le=60)
    distance: float=Field(gt=0,le=250)
class Heartbeat(BaseModel):
    occupied: bool=False
    fault: bool=False
    sensors: int|None=Field(default=None,ge=0,le=1023)
    displays: str|None=Field(default=None,pattern=r"^[0-3]{3}$")
    directions: str|None=Field(default=None,pattern=r"^[IOD]{3}$")
class Ack(BaseModel):
    id: str
    event_id: str
class Learn(BaseModel):
    predicted: float=Field(gt=0,le=60)
    observed: float=Field(gt=0,le=120)

@app.get("/")
def home(): return FileResponse(ROOT/"web"/"index.html")
@app.get("/vehicle")
def vehicle(): return FileResponse(ROOT/"web"/"vehicle.html")
@app.get("/health")
def health(): return {"status":"ok","prototype":True}
@app.get("/api/state",dependencies=[Depends(auth)])
def get_state(): return snapshot()
@app.post("/api/settings",dependencies=[Depends(auth)])
def settings(s:Settings):
    with lock:
        if DEMO_ONLY and s.mode=="live": raise HTTPException(403,"Cloud simulation only")
        if s.mode is not None and s.mode not in ("demo","live"): raise HTTPException(400,"Invalid mode")
        if s.scenario is not None and s.scenario not in SCENARIOS: raise HTTPException(400,"Invalid scenario")
        if s.surface is not None and s.surface not in ("Dry","Wet","Low friction"): raise HTTPException(400,"Invalid surface")
        if s.command is not None and s.command not in ("play","pause","reset"): raise HTTPException(400,"Invalid command")
        if (s.lat is None)!=(s.lon is None): raise HTTPException(400,"Both centre coordinates required")
        if s.mode is not None and s.mode!=state["mode"]: clear_runtime();state["mode"]=s.mode
        if s.scenario is not None and s.scenario!=state["scenario"]: clear_runtime();state["scenario"]=s.scenario
        if s.surface is not None: state["surface"]=s.surface
        if s.margin is not None: state["margin"]=s.margin
        if s.lat is not None: state["origin"]=(s.lat,s.lon);clear_runtime()
        if s.command=="reset": clear_runtime()
        elif s.command=="play" and state["mode"]=="demo":
            if elapsed()>=45: clear_runtime()
            if not state["running"]: state["started"]=clock();state["running"]=True
        elif s.command=="pause" and state["mode"]=="demo": state["elapsed"]=elapsed();state["running"]=False
        if s.demo_fault is not None:
            if state["mode"]!="demo": raise HTTPException(409,"Fault injection is simulation only")
            state["demo_fault"]=s.demo_fault
        return snapshot()
@app.post("/api/gps",dependencies=[Depends(auth)])
def gps(g:GPS):
    if DEMO_ONLY: raise HTTPException(403,"Cloud simulation only")
    with lock:
        if state["mode"]!="live": raise HTTPException(409,"Switch to live mode first")
        if not state["origin"]: raise HTTPException(409,"Configure junction centre")
        if g.kind not in TYPES: raise HTTPException(400,"Unsupported vehicle type")
        if not all(math.isfinite(x) for x in (g.lat,g.lon,g.accuracy,g.timestamp)) or abs(time.time()-g.timestamp)>6 or g.accuracy>10 or g.speed is None or g.heading is None:
            state["tracks"].pop(g.id,None);state["rejected"][g.id]=clock(); raise HTTPException(422,"Location stale, inaccurate or missing speed/heading")
        mapped=gps_to_approach(g.lat,g.lon,g.heading,*state["origin"])
        if not mapped: state["tracks"].pop(g.id,None);state["rejected"][g.id]=clock();raise HTTPException(422,"Off-road, outbound or ambiguous approach")
        side,d=mapped
        state["rejected"].pop(g.id,None)
        state["tracks"][g.id]=Track(g.id,g.kind,side,d,g.speed,g.accuracy,clock()-max(0,time.time()-g.timestamp),"GPS",g.heading)
        return {"accepted":True,"approach":side,"distance_m":round(d,2)}
@app.post("/api/sensor",dependencies=[Depends(auth)])
def sensor(s:Sensor):
    if DEMO_ONLY: raise HTTPException(403,"Cloud simulation only")
    with lock:
        if state["mode"]!="live": raise HTTPException(409,"Switch to live mode first")
        if s.approach not in HEADINGS or not s.id.startswith("S-"): raise HTTPException(400,"Invalid sensor track")
        state["tracks"][s.id]=Track(s.id,"unknown",s.approach,s.distance,s.speed,.5,clock(),"SENSOR",HEADINGS[s.approach])
        return {"accepted":True}
@app.post("/api/hardware/heartbeat",dependencies=[Depends(auth)])
def heartbeat(h:Heartbeat):
    if DEMO_ONLY: raise HTTPException(403,"Cloud simulation only")
    with lock:
        state.update(heartbeat=clock(),occupied=h.occupied or bool((h.sensors or 0)&0x3c0),sensor_fault=h.fault,
                     sensor_mask=h.sensors,board_levels={a:LEVELS[int(x)] for a,x in zip(APPROACHES,h.displays)} if h.displays else None,
                     directions=dict(zip(APPROACHES,h.directions)) if h.directions else None)
        result=snapshot()
        return {"command":result["roadside"],"displays":result["displays"]}
@app.get("/api/vehicle/{id}",dependencies=[Depends(auth)])
def vehicle_state(id:str):
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,30}",id): raise HTTPException(400,"Invalid vehicle ID")
    with lock:
        state["seen"][id]=clock()
        s=snapshot();r=next((x for x in s["vehicles"] if x["id"]==id),None)
        return {"mode":s["mode"],"vehicle":r,"roadside":s["roadside"],"coverage_fault":s["sensor_fault"]}
@app.post("/api/ack",dependencies=[Depends(auth)])
def acknowledge(a:Ack):
    with lock:
        found=next((p for p in state["active"].values() if p["event_id"]==a.event_id and a.id in p["vehicles"]),None)
        if not found: raise HTTPException(409,"Event no longer active")
        k=(a.id,a.event_id)
        if k not in state["acks"]:
            state["acks"][k]=clock()
            add_event({"event_id":a.event_id,"type":"client_ack","vehicles":a.id,"risk":found["risk"],"source":state["mode"],"latency_ms":round((clock()-found["created"])*1000,1)})
        return {"acknowledged":True}
@app.post("/api/learn",dependencies=[Depends(auth)])
def learn(x:Learn):
    with lock:
        if state["mode"]!="demo": raise HTTPException(409,"Learning is simulation-only")
        before=state["factor"];state["factor"]=max(.75,min(3,.7*before+.3*x.observed/x.predicted))
        state["learning"].append({"predicted":x.predicted,"observed":x.observed,"factor":round(state["factor"],3),"source":"simulated"})
        return snapshot()
@app.get("/api/events.csv",dependencies=[Depends(auth)])
def events():
    out=io.StringIO()
    fields=["at","event_id","type","vehicles","risk","source","latency_ms"]
    w=csv.DictWriter(out,fieldnames=fields);w.writeheader()
    with lock: w.writerows(state["events"])
    return Response(out.getvalue(),media_type="text/csv",headers={"Content-Disposition":"attachment; filename=junction_events.csv"})
