import unittest,time
from fastapi.testclient import TestClient
from software.main import app,KEY,state,lock,clear_runtime
from software.prediction import Track,conflicts,gps_to_approach,interval,stopping_distance

class ModelTests(unittest.TestCase):
    def test_conflict(self):
        a=Track("A","car","W",60,80/3.6,0,0,"SIM")
        b=Track("B","tractor","S",6,12/3.6,0,0,"SIM")
        self.assertEqual(conflicts([a,b],0)[0]["risk"],"HIGH")
    def test_separated(self):
        a=Track("A","car","W",140,30/3.6,0,0,"SIM")
        b=Track("B","tractor","S",3,30/3.6,0,0,"SIM")
        self.assertFalse(conflicts([a,b],0))
    def test_uncertainty(self):
        a=Track("A","car","W",105,60/3.6,0,0,"SIM")
        b=Track("B","tractor","S",6,12/3.6,0,0,"SIM")
        self.assertEqual(conflicts([a,b],0)[0]["risk"],"MODERATE")
    def test_same_approach_excluded(self):
        a=Track("A","car","W",25,10,0,0,"SIM")
        b=Track("B","truck","W",25,10,0,0,"SIM")
        self.assertFalse(conflicts([a,b],0))
    def test_stationary_occupied(self):
        a=Track("A","car","W",-2,0,0,0,"SIM")
        self.assertEqual(interval(a,0)[1],float("inf"))
    def test_weather(self):
        self.assertGreater(stopping_distance(20,.4),stopping_distance(20,.7))
    def test_projection(self):
        a=gps_to_approach(0,-64/111320,90,0,0)
        self.assertEqual(a[0],"W");self.assertAlmostEqual(a[1],60,places=3)
        self.assertIsNone(gps_to_approach(.001,.001,90,0,0))
        self.assertIsNone(gps_to_approach(0,-64/111320,270,0,0))

class ApiTests(unittest.TestCase):
    def setUp(self):
        with lock:
            clear_runtime();state.update(mode="demo",scenario="conflict",factor=1.,margin=.5,origin=None,surface="Dry",events=[],learning=[])
        self.c=TestClient(app);self.c.headers.update({"X-JG-Key":KEY})
    def post(self,path,x):return self.c.post(path,json=x)
    def test_auth(self):
        self.assertEqual(TestClient(app).get("/api/state").status_code,401)
    def test_multifleet(self):
        s=self.post("/api/settings",{"scenario":"mixed"}).json()
        self.assertEqual(len(s["vehicles"]),10)
        self.assertGreater(len(s["pairs"]),1)
        self.assertEqual(self.c.get("/").status_code,200)
        self.assertEqual(self.c.get("/vehicle").status_code,200)
    def test_two_client_acknowledgements(self):
        a=self.c.get("/api/vehicle/JG-001").json()["vehicle"]
        b=self.c.get("/api/vehicle/JG-002").json()["vehicle"]
        self.assertTrue(a["connected"] and b["connected"])
        e=a["events"][0]["event_id"];self.assertEqual(e,b["events"][0]["event_id"])
        self.assertEqual(self.post("/api/ack",{"id":"invalid","event_id":e}).status_code,409)
        for i in (a["id"],b["id"]):
            self.assertEqual(self.post("/api/ack",{"id":i,"event_id":e}).status_code,200)
        self.assertEqual(self.c.get("/api/state").json()["acks"],2)
        self.assertEqual(self.post("/api/ack",{"id":a["id"],"event_id":e}).status_code,200)
        self.assertEqual(self.c.get("/api/state").json()["acks"],2)
        self.assertEqual(self.c.get("/api/events.csv").text.count("client_ack"),2)
    def test_live_gps_and_stale(self):
        self.post("/api/settings",{"mode":"live","lat":0,"lon":0})
        g={"id":"phone-a","kind":"car","lat":0,"lon":-64/111320,"accuracy":2,"speed":20,"heading":90,"timestamp":time.time()}
        self.assertEqual(self.post("/api/gps",g).status_code,200)
        self.assertEqual(self.c.get("/api/state").json()["vehicles"][0]["source"],"GPS")
        g["timestamp"]-=20
        self.assertEqual(self.post("/api/gps",g).status_code,422)
        self.assertTrue(self.c.get("/api/state").json()["sensor_fault"])
    def test_hardware_command(self):
        self.assertEqual(self.post("/api/hardware/heartbeat",{"occupied":False,"fault":False}).json()["command"],"WARN")
        self.post("/api/settings",{"mode":"live"})
        self.assertEqual(self.post("/api/hardware/heartbeat",{"occupied":True,"fault":False}).json()["command"],"WARN")
        self.assertEqual(self.post("/api/hardware/heartbeat",{"occupied":False,"fault":True}).json()["command"],"FAULT")
        self.assertEqual(self.post("/api/sensor",{"id":"S-123","approach":"W","speed":10,"distance":50}).status_code,200)
        rows=self.c.get("/api/state").json()["vehicles"]
        self.assertEqual(rows[0]["kind"],"unknown")
    def test_no_source_mixing(self):
        self.assertEqual(self.post("/api/sensor",{"id":"S-1","approach":"W","speed":1,"distance":1}).status_code,409)
    def test_calibration(self):
        before=self.c.get("/api/state").json()["factor"]
        self.assertGreater(self.post("/api/learn",{"predicted":4,"observed":6}).json()["factor"],before)
    def test_playback(self):
        self.post("/api/settings",{"command":"play"});time.sleep(.08)
        self.assertGreater(self.post("/api/settings",{"command":"pause"}).json()["elapsed"],0)
        self.assertEqual(self.post("/api/settings",{"command":"reset"}).json()["elapsed"],0)
if __name__=="__main__": unittest.main()
