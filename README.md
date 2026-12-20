<p align="center">
  <img src="web/icon.png" width="100" alt="Junction Guard">
</p>

<h1 align="center">Junction Guard </h1>

<h3 align="center">Predict Early. Warn Both.</h3>

<p align="center">
  <b>RURAL CONNECT | Road Safety Hackathon 2027</b>
</p>

<p align="center">
  <b>PS 01 : Safer Speeds on Rural Roads and Highways</b>
</p>

<p align="center">
  <img src="https://coers.iitm.ac.in/wp-content/uploads/2025/10/CoERS_logo_new_1-01-2.png" height="90" alt="CoERS IIT Madras">
  &nbsp;&nbsp;&nbsp;&nbsp;
  <img src="https://odisha.paniit.org/_astro/wordmark-on-sand.BUeC1ygY.png" height="90" alt="PanIIT Odisha Summit">
</p>

<p align="center">
  <b>CoERS, IIT Madras | PanIIT Alumni India | Government of Odisha</b>
</p>

<p align="center">
  <b>Samruddha Odisha 2036 • Viksit Bharat 2047</b>
</p>

<hr>

## 1. Live Demo

| Access | Details |
|---|---|
| Dashboard | [Open Dashboard](https://junctionguard41-production.up.railway.app/) |
| Vehicle Interface | [Open Mobile Interface](https://junctionguard41-production.up.railway.app/vehicle) |
| Public Demo Session Key | `JunctionGuard2026` |
| Installation | Not required |

### How to Access

1. Open the dashboard.
2. Enter `JunctionGuard2026` as the session key.
3. Click **Connect**.
4. Select a traffic scenario.
5. Click **Play** to observe vehicle movement and predicted conflicts.

### Test Vehicle Notifications

1. Open the vehicle interface on two smartphones.
2. Enter the same demo session key.
3. Assign vehicle IDs `JG-001` and `JG-002`.
4. Click **Connect vehicle** on both devices.
5. Select the Car & Tractor Conflict scenario on the dashboard.
6. Reset and play the simulation.
7. Observe warning alerts on both connected devices.

Keep the phone pages open to receive alerts.

The public deployment supports simulation only. Live GPS and
physical hardware integration are restricted to controlled local testing.

## 2. Problem Statement
At unsignalised rural–highway junctions, vehicles approaching from different directions may enter the intersection simultaneously, creating a risk of collision. High speeds, limited visibility, varying vehicle speeds and unpredictable crossing behaviour increase this risk.

Conventional static warning signs cannot detect approaching vehicles, predict potential conflicts or provide timely warnings to individual road users.

Junction Guard aims to address this gap through predictive collision-risk assessment, roadside sensors, GPS-based vehicle tracking and early warning notifications.

Rural roads and highways often intersect at unsignalised junctions
where cars, motorcycles, trucks, buses and agricultural vehicles
travel at different speeds.

Limited visibility, overspeeding and a lack of real-time warnings
can leave drivers with insufficient time to react to potential
collisions.

Conventional static road signs cannot predict the movement of
approaching vehicles or provide situation-specific warnings.

## 3. Our Solution

Junction Guard is a hardware and software-based predictive
road safety prototype designed to identify potential junction
conflicts and warn affected road users before impact.

### Key Features

- Multi-vehicle traffic simulation and tracking.
- GPS-based tracking of connected, consenting vehicles.
- Real-time conflict prediction.
- Adaptive crossing-duration estimation.
- Road-condition-based speed modelling.
- Direction-specific roadside warning displays.
- Collision alerts on connected smartphones.
- Fault detection and caution warnings.
- Interactive dashboard and experimental data export.

## 4. System Architecture

```mermaid
flowchart TD
    A[Approaching Vehicles] --> B[IR Roadside Sensors]
    A --> C[Connected GPS Devices]
    B --> D[ESP32 Controller]
    D --> E[FastAPI Backend]
    C --> E
    E --> F[VERA-X Prediction Engine]
    F --> G[Roadside Warning Displays]
    F --> H[Vehicle Phone Alerts]
    F --> I[Monitoring Dashboard]
    D --> J[FAIL GUARD]
    J --> G
```

### Core Innovations

**VERA-X:** Estimates vehicle arrival and junction occupancy
times to predict potential conflicts before vehicles intersect.

**FAIL GUARD:** Detects certain sensor and communication faults
and generates caution warnings when system information is unreliable.

**Dual Warning Mechanism:** Sends warnings through roadside LED
displays and connected vehicle phone interfaces.

## 5. Hardware Components
## 5. Hardware Architecture

Junction Guard integrates roadside sensors, embedded processing
and electronic warning displays to support predictive road safety.

### Hardware Components

| Component | Quantity | Purpose |
|---|---:|---|
| ESP32 WROOM-32 | 1 | Central processing and communication |
| IR Obstacle Sensors | 10 | Vehicle detection, speed and direction estimation |
| MAX7219 LED Matrix | 3 | Direction-specific warning indicators |
| PCF8575 | 1 | GPIO expansion |
| 74HCT245N | 1 | Display logic-level conversion |
| HC-SR04 Ultrasonic Sensors | 3 | Planned occupancy verification |
| Power Supply and Wiring | As required | Electrical connections |

Six IR sensors estimate vehicle movement across three approaches.
Four additional sensors provide junction-boundary observations.

### Prototype Specifications

| Parameter | Specification |
|---|---|
| Platform dimensions | 120 × 90 cm |
| Highway width | 24 cm |
| Rural road width | 16 cm |
| Intersection | Intelligent T-junction |
| Risk assessment architecture | VERA-X |
| Fault-monitoring architecture | FAIL GUARD |
| Warning system | Three independent electronic displays |

### Key Hardware Features

- Multi-directional vehicle monitoring.
- Dynamic roadside warning displays.
- Multi-sensor integration.
- GPS-enabled hardware–software coordination.
- Low-cost and energy-efficient design objective.
- Modular and scalable architecture.
- Camera-independent roadside vehicle detection.

### Hardware Documentation

- [Hardware Guide](hardware/README.md)
- [ESP32 Firmware](hardware/junction_guard/)
- [Serial Bridge](hardware/serial_bridge.py)

**Current Stage:** Physical hardware integration and validation
are in progress.
<!-- 
| Component | Quantity | Purpose |
|---|---:|---|
| ESP32 WROOM-32 | 1 | Processing and communication |
| IR Sensors | 10 | Vehicle movement detection |
| MAX7219 LED Matrix | 3 | Direction-specific warnings |
| PCF8575 | 1 | Sensor input expansion |
| 74HCT245N | 1 | Display logic-level conversion |
| HC-SR04 Ultrasonic Sensor | 3 | Planned occupancy verification |
| Power Supply and Wiring | As required | Electrical connections |

Six IR sensors estimate vehicle movement across three approaches.
Four additional sensors provide junction-boundary observations. -->

Hardware documentation: [Hardware Guide](hardware/README.md)

## 6. Technologies Used

- Python and FastAPI
- HTML, CSS and JavaScript
- Browser Geolocation API
- ESP32 and Arduino IDE
- PySerial
- REST APIs
- Railway Cloud Deployment
- Git and GitHub

## 7. Run Locally

Clone the repository:

```powershell
git clone https://github.com/riddhi-ai/JunctionGuard-RoadSafety.git
cd JunctionGuard-RoadSafety
```

Install dependencies and start the application:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run.py
```

Open http://localhost:8000 and enter the private local session
key displayed in the terminal.

### Connect Hardware

After verifying wiring and uploading the firmware, connect
the ESP32 through USB.

```powershell
$key = Read-Host "Local session key"
.\.venv\Scripts\python.exe hardware/serial_bridge.py --port COM5 --key $key
```

Replace `COM5` with the actual ESP32 port.

Live GPS requires user consent, trusted HTTPS and a configured
test junction.

## 8. Project Structure

```text
JunctionGuard/
├── software/        Backend and prediction algorithms
├── web/             Dashboard and mobile interface
├── hardware/        ESP32 firmware and serial bridge
├── tests/           Automated software tests
├── experiments/     Test results and trial data
├── documentation/   Technical documentation
├── Dockerfile       Deployment configuration
├── requirements.txt
├── run.py
└── README.md
```

## 9. Testing and Current Progress

**22 out of 22 automated software tests passed.**

[Test Results](experiments/automated_test_results.txt)

Run the tests:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

| Feature | Status |
|---|---|
| Collision prediction engine | Implemented |
| Interactive dashboard | Implemented |
| Multi-vehicle simulation | Implemented |
| GPS tracking interface | Implemented |
| Connected phone alerts | Implemented |
| Railway deployment | Configured |
| Hardware integration interface | Implemented |
| Physical hardware validation | Pending |
| Ultrasonic integration | Planned |

## 10. Expected Road Safety Impact

- Earlier awareness of potential junction conflicts.
- Improved driver reaction opportunities.
- Situation-specific roadside warnings.
- Affordable monitoring of rural junctions.
- Support for future scalable road safety deployments.

Future experiments will measure warning lead time, speed estimation
accuracy, false warnings, missed warnings and notification latency.

Actual accident reduction has not yet been established.

## 11. Future Roadmap

- Complete physical hardware testing and calibration.
- Integrate ultrasonic occupancy sensors.
- Improve GPS and roadside sensor association.
- Evaluate warning accuracy and communication latency.
- Explore solar-powered roadside installations.
- Conduct supervised pilot studies.

## 12. Our Team

| Team Member | Responsibilities |
|---|---|
| **Riddhi Naskari** | Software Development, Backend, GPS Interface, Dashboard, Testing and Deployment |
| **Vishwanand Idhole** | Hardware Development, IoT, Robotics, ESP32 and Sensor Integration |

---

**Junction Guard - Predict Early. Warn Both.**

*Research prototype for controlled demonstrations only.
Not a certified collision-prevention system.
Absence of a warning does not indicate that it is safe to cross.*public-road use.*
