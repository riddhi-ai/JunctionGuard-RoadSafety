"""Lab-only ten-channel roadside telemetry and approach-specific warning model."""
APPROACHES = ("W", "E", "S")
SENSORS = (
    ("S1","W","Upstream"),("S2","W","Downstream"),
    ("S3","E","Upstream"),("S4","E","Downstream"),
    ("S5","S","Upstream"),("S6","S","Downstream"),
    ("S7","ZONE","Boundary"),("S8","ZONE","Boundary"),
    ("S9","ZONE","Boundary"),("S10","ZONE","Boundary"),
)
# Order also defines serial protocol priority. Neither IDLE nor CAUTION is a clearance.
LEVELS=("IDLE","CAUTION","WARN","FAULT")
def display_commands(rows, pairs, fault=False, occupied=False):
    out=dict.fromkeys(APPROACHES,"IDLE")
    by_id={r["id"]:r["approach"] for r in rows}
    for pair in pairs:
        for vid in pair["vehicles"]:
            side=by_id.get(vid)
            if side in out:
                level="WARN" if pair["risk"]=="HIGH" else "CAUTION"
                if LEVELS.index(level)>LEVELS.index(out[side]): out[side]=level
    if occupied: out=dict.fromkeys(APPROACHES,"WARN")
    if fault: out={s:("WARN" if v=="WARN" else "FAULT") for s,v in out.items()}
    return out

def sensor_rows(mask, known, simulated=False):
    return [{"id":ident,"approach":side,"role":role,
             "status":("DETECTED" if mask & (1<<i) else "CLEAR") if known else "UNKNOWN",
             "source":"SIMULATED" if simulated else "BOARD" if known else "UNAVAILABLE"}
            for i,(ident,side,role) in enumerate(SENSORS)]

def demo_mask(rows):
    # Illustrative detector overlay, not a physical measurement.
    mask=0
    for r in rows:
        d=r["distance"]; side=r["approach"]
        if side not in APPROACHES: continue
        i=APPROACHES.index(side)*2
        if 50<=d<=56: mask|=1<<i
        if 25<=d<=31: mask|=1<<(i+1)
        if -8<=d<=0: mask|=1<<(6+APPROACHES.index(side))
        if -16<=d<-8: mask|=1<<9
    return mask
