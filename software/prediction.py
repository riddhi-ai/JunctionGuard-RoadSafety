"""Conservative shared-zone model. Units: metres and seconds; not road-certified."""
from dataclasses import dataclass
from math import cos, radians, isfinite
from itertools import combinations

TYPES = {"car":4.5,"motorcycle":2.1,"truck":12.0,"bus":11.0,"tractor":6.0,
         "auto":2.8,"bicycle":1.8,"ambulance":5.5,"van":5.0,"pedestrian":0.6,
         "animal":2.0,"unknown":6.0}
ZONE=8.0
HEADINGS={"W":90.0,"E":270.0,"S":0.0}
# Shared broad conflict zone, NOT individual lane-turn geometry.
@dataclass
class Track:
    id: str
    kind: str
    approach: str
    distance: float  # front bumper distance to zone entry; negative after entry
    speed: float
    accuracy: float
    stamp: float
    source: str
    heading: float = 0.0

def interval(t, now, factor=1.0, margin=0.5):
    """Return (entry, exit, uncertainty) or None if already cleared/too distant.
    Stationary occupied tracks remain indefinite; stopped approaching tracks are
    reported unknown by state logic, never a guarantee of clearance.
    """
    age=max(0,now-t.stamp)
    length=TYPES[t.kind]
    traverse=(ZONE+length)*factor
    if t.speed < 0.15:
        if -traverse-t.accuracy <= t.distance <= t.accuracy:
            return (0.0, float("inf"), margin)
        return None
    d=t.distance-t.speed*age
    # location error is used to widen timing; don't discard tracks until error clears the zone
    if d+traverse+t.accuracy < 0:
        return None
    a=max(0,d/t.speed); b=max(0,(d+traverse)/t.speed)
    u=margin+t.accuracy/max(t.speed,0.15)+age*0.25
    if a-u>15: return None
    return (a,b,u)

def conflicts(tracks, now, factor=1.0, margin=.5):
    result=[]
    for x,y in combinations(tracks,2):
        # Same-approach rear-end safety is out of scope; opposite/turn movements
        # share the conservative zone because turn intention is not known.
        if x.approach==y.approach: continue
        a=interval(x,now,factor,margin); b=interval(y,now,factor,margin)
        if not a or not b: continue
        hi=max(a[0],b[0]) <= min(a[1],b[1])
        maybe=max(0,a[0]-a[2],b[0]-b[2]) <= min(a[1]+a[2],b[1]+b[2])
        if hi or maybe:
            result.append({"vehicles":sorted([x.id,y.id]),"risk":"HIGH" if hi else "MODERATE",
                           "time":round(max(a[0],b[0]) if hi else max(0,a[0]-a[2],b[0]-b[2]),2)})
    return result

def gps_to_approach(lat,lon,heading,origin_lat,origin_lon,tolerance=7):
    """Small-area equirectangular projection; configured surveyed T-junction only.
    Return approach and distance to entry; reject ambiguous/off-road/outbound fixes.
    """
    y=(lat-origin_lat)*111320; x=(lon-origin_lon)*111320*cos(radians(origin_lat))
    candidates=[]
    for approach, cross, d in [("W",abs(y),-x-4),("E",abs(y),x-4),("S",abs(x),-y-4)]:
        delta=abs((heading-HEADINGS[approach]+180)%360-180)
        if cross<=tolerance and -12<=d<=250 and delta<=40:
            candidates.append((cross+delta*.05,approach,d))
    candidates.sort()
    if not candidates or (len(candidates)>1 and candidates[1][0]-candidates[0][0]<2):
        return None
    return candidates[0][1], candidates[0][2]

def stopping_distance(speed,friction,reaction=1.5):
    return speed*reaction+speed**2/(2*friction*9.81)

def advisory_speed(distance,friction,reaction=1.5):
    return max(0,-friction*9.81*reaction+((friction*9.81*reaction)**2+2*friction*9.81*max(0,distance))**.5)
