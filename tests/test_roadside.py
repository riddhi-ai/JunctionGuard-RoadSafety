import unittest
from fastapi.testclient import TestClient
from software import main as m
from software.roadside import display_commands,sensor_rows
class RoadsideTests(unittest.TestCase):
    def setUp(self):
        with m.lock:
            m.clear_runtime()
            m.state.update(mode="demo",scenario="separated",factor=1.,margin=.5,surface="Dry",origin=None,events=[],learning=[])
        self.c=TestClient(m.app,headers={"X-JG-Key":m.KEY})
    def post(self,path,body):return self.c.post(path,json=body)
    def test_direction_specific(self):
        rows=[{"id":"a","approach":"W"},{"id":"b","approach":"S"}]
        self.assertEqual(display_commands(rows,[{"vehicles":["a","b"],"risk":"HIGH"}]),{"W":"WARN","E":"IDLE","S":"WARN"})
    def test_all_channels(self):
        self.assertEqual(len(sensor_rows(1023,True)),10)
        self.assertEqual([r["status"] for r in sensor_rows(513,True)],["DETECTED"]+["CLEAR"]*8+["DETECTED"])
        self.assertTrue(all(r["status"]=="UNKNOWN" for r in sensor_rows(0,False)))
    def test_demo_fault(self):
        s=self.post("/api/settings",{"demo_fault":True}).json()
        self.assertEqual(set(s["displays"].values()),{"FAULT"})
        self.assertTrue(s["sensor_fault"])
        self.assertEqual(len(s["sensors"]),10)
        self.assertTrue(all(r["source"]=="SIMULATED" for r in s["sensors"]))
    def test_heartbeat_and_boundary(self):
        self.post("/api/settings",{"mode":"live"})
        r=self.post("/api/hardware/heartbeat",{"sensors":512,"fault":False,"occupied":False,"displays":"012","directions":"IOD"})
        self.assertEqual(r.status_code,200)
        self.assertEqual(set(r.json()["displays"].values()),{"WARN"})
        s=self.c.get("/api/state").json()
        self.assertEqual(s["sensors"][9]["status"],"DETECTED")
        self.assertEqual(s["board_displays"]["S"],"WARN")
        self.assertEqual(s["directions"]["E"],"O")
    def test_east_approach(self):
        self.post("/api/settings",{"mode":"live"})
        self.assertEqual(self.post("/api/sensor",{"id":"S-east","approach":"E","speed":10,"distance":40}).status_code,200)
        self.post("/api/hardware/heartbeat",{"sensors":0,"displays":"000","directions":"DID"})
        self.assertEqual(self.c.get("/api/state").json()["vehicles"][0]["approach"],"E")
    def test_invalid_mask(self):
        self.assertEqual(self.post("/api/hardware/heartbeat",{"sensors":1024}).status_code,422)
    def test_cloud_guard(self):
        before=m.DEMO_ONLY
        try:
            m.DEMO_ONLY=True
            self.assertEqual(self.post("/api/settings",{"mode":"live"}).status_code,403)
            self.assertEqual(self.post("/api/hardware/heartbeat",{}).status_code,403)
            self.assertEqual(self.post("/api/sensor",{"id":"S-a","approach":"W","speed":10,"distance":40}).status_code,403)
            self.assertEqual(self.c.get("/api/state").status_code,200)
        finally:m.DEMO_ONLY=before
if __name__=="__main__":unittest.main()
