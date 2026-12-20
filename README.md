<p align="center"><img src="web/icon.png" width="90" alt="Junction Guard icon"></p>

# Junction Guard 4.1
**Predict Early. Warn Both.**

RURAL CONNECT 4.0 | Road Safety Hackathon 2027  
PS 01 — Safer Speeds on Rural Roads and Highways

## 1. The Problem
1. The Problem
At unsignalised rural–highway junctions, vehicles approaching from different directions may enter the intersection simultaneously, creating a risk of collision. High speeds, limited visibility, varying vehicle speeds and unpredictable crossing behaviour increase this risk.

Conventional static warning signs cannot detect approaching vehicles, predict potential conflicts or provide timely warnings to individual road users.

Junction Guard aims to address this gap through predictive collision-risk assessment, roadside sensors, GPS-based vehicle tracking and early warning notifications.

When a tractor enters a highway from a village road, a fast-moving car may reach the same junction at the same time. Ordinary warning signs cannot detect this danger.

Junction Guard aims to warn road users before a possible collision.

## 2. Our Solution
- Detect vehicles using ten roadside IR sensors.
- Track participating vehicles using their phones’ GPS.
- Estimate their speed, direction and arrival time.
- Use **VERA-X** to predict whether vehicles may cross paths.
- Show separate warnings on three roadside displays and send collision-risk notifications to both connected vehicles.
- Use **FAIL GUARD** to show caution when certain sensor faults are detected.

## 3. How It Works

```mermaid
flowchart TD
    A[Vehicles approach junction] --> B[IR sensors detect movement]
    B --> C[ESP32 measures speed and direction]
    C --> D[Prediction system checks for possible conflicts]
    G[Phone GPS: position, speed and direction] --> D
    D --> E[Roadside warning displays]
    D --> F[Laptop dashboard]
    D --> H[Vehicle A notification]
    D --> I[Vehicle B notification]
```

Six sensors measure movement on three roads. Four more observe the junction boundary. The laptop shows detected vehicles, predicted risks and warnings.

### GPS Tracking & Vehicle Notifications

- Drivers connect to the vehicle interface and allow GPS tracking.
- Phone location, speed and direction (when available) help the software estimate when each vehicle may reach the junction.
- When a possible conflict is predicted, both connected vehicle pages receive warnings. The dashboard records their acknowledgements.
- This complements roadside sensor detection; a vehicle without a connected phone cannot receive a personal notification.

Alerts use the network, not the GPS signal itself. The phone page must remain connected and active; sound and vibration depend on browser support. Background push notifications are not implemented. GPS and roadside tracks are not yet automatically matched to the same vehicle.

**Technologies:** Python, FastAPI, HTML, CSS, JavaScript, browser Geolocation API, ESP32, pySerial and Railway.

## 4. How to Run

Open the project folder in VS Code and run:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run.py
```

1. Open [http://localhost:8000](http://localhost:8000).
2. Enter the session key from the terminal.
3. Select the car-and-tractor simulation.
4. Observe vehicle movement and warning messages.

**Phone demo:** Connect two phones to the same trusted Wi-Fi. Open `http://LAPTOP_IP:8000/vehicle`, enter the same session key and use IDs JG-001 and JG-002. Keep the pages open and reset the scenario to observe alerts on both phones. This mode uses simulated locations.

**Live GPS lab test:** Use a trusted HTTPS connection, set the controlled test junction’s coordinates, switch to GPS + roadside sensors, and start GPS on participating phones with consent. See [architecture notes](documentation/architecture.md).

## 5. Hardware Used

| Component | Quantity | Purpose |
|---|---:|---|
| ESP32 WROOM-32 | 1 | Processes sensor data |
| IR sensors | 10 | Detect vehicle movement |
| MAX7219 LED matrix | 3 | Shows roadside warnings |
| PCF8575 | 1 | Connects additional sensors |
| 74HCT245N | 1 | Converts display logic levels |
| Power supplies and wires | As needed | Power and connections |
| HC-SR04 ultrasonic | 3 | Planned occupancy detection |

**Cost:** To be updated using actual purchase records.

After checking the wiring and uploading the firmware, connect the ESP32 via USB:

```powershell
$key = Read-Host "Local session key"
.\.venv\Scripts\python.exe hardware/serial_bridge.py --port COM5 --key $key
```

Replace COM5 with the actual port. See [hardware guide](hardware/README.md).

## 6. Testing & Expected Impact

**22 out of 22 software tests passed.** [View test results](experiments/automated_test_results.txt).

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The software tests cover simulated traffic, GPS input checks, predicted conflicts, client acknowledgement and hardware commands. Physical sensor tests and real-device notification performance are still pending.

We aim to improve early hazard awareness. Future trials will measure detection errors, warning lead time, notification acknowledgement time and hardware response time. Accident reduction is not yet proven.

## 7. Project Links
- Railway demo: Add URL (simulation only)
- Demo video: Add URL
- Pitch deck: Add URL

Keep session keys private. Live GPS requires consent and trusted HTTPS.

## 8. Our Team
- **Riddhi Naskari:** Software, dashboard, GPS interface, testing and deployment.
- **Vishwanand Idhole:** Hardware, IoT, sensors and ESP32 integration.

**Next steps:** Test hardware, measure performance and integrate ultrasonic sensors. The current model cannot detect every vehicle or every type of collision. No warning does not mean it is safe to cross.

*Research prototype for controlled demonstrations only. Not for public-road use.*
