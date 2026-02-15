from flask import Flask, render_template, jsonify, request
from enum import Enum, auto
import threading
import time
from datetime import datetime
import os

# Get the directory where this script is located
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(__name__, template_folder=os.path.join(BASE_DIR, 'templates'))

# Configuration
TICK_MS = 1000  # 1-second tick
DEFAULT_GREEN = 20
DEFAULT_YELLOW = 3
DEFAULT_ALLRED = 1
RAIN_YELLOW = 5  # Longer yellow in rain conditions
RAIN_ALLRED = 2  # Longer clearance in rain
RAIN_GREEN = 15  # Shorter green cycles in rain
WALK_TIME = 7
PED_EXTENSION = 5

# State definitions
class State(Enum):
    NS_GREEN = auto()
    NS_YELLOW = auto()
    ALL_RED1 = auto()
    EW_GREEN = auto()
    EW_YELLOW = auto()
    ALL_RED2 = auto()
    PED_NS_WALK = auto()
    PED_EW_WALK = auto()
    NIGHT = auto()

# Traffic Controller (same logic, no UI)
class TrafficController:
    def __init__(self):
        self.state = State.NS_GREEN
        self.timer = DEFAULT_GREEN
        self.green_ns = DEFAULT_GREEN
        self.green_ew = DEFAULT_GREEN
        self.yellow = DEFAULT_YELLOW
        self.allred = DEFAULT_ALLRED
        self.base_green = DEFAULT_GREEN
        self.base_yellow = DEFAULT_YELLOW
        self.base_allred = DEFAULT_ALLRED
        self.ped_ns = False
        self.ped_ew = False
        self.ped_ns_served = False
        self.ped_ew_served = False
        self.emergency_ns = False
        self.emergency_ew = False
        self.night_mode = False
        self.rain_mode = False
        self.blink_on = True
        self.blink_counter = 0
        self.running = True
        self.logs = ["✓ Simulator started", "✓ All systems operational"]
        self.lock = threading.RLock()  # Use RLock to allow reentrant locking

    def tick(self):
        if not self.running:
            return

        with self.lock:
            # Apply rain mode timing adjustments
            if self.rain_mode:
                self.yellow = RAIN_YELLOW
                self.allred = RAIN_ALLRED
                self.green_ns = RAIN_GREEN
                self.green_ew = RAIN_GREEN
            else:
                self.yellow = self.base_yellow
                self.allred = self.base_allred
                self.green_ns = self.base_green
                self.green_ew = self.base_green
            
            if self.night_mode:
                self.blink_counter += 1
                if self.blink_counter >= 1:
                    self.blink_on = not self.blink_on
                    self.blink_counter = 0
                return

            if self.timer > 0:
                self.timer -= 1

            if self.timer <= 0:
                self._advance_state()

    def _advance_state(self):
        if self.state == State.NS_GREEN:
            # Check if emergency mode just ended
            if self.emergency_ns:
                self.emergency_ns = False
                self.log("Emergency NS completed - resuming normal operation")
                self.state = State.NS_YELLOW
                self.timer = self.yellow
            elif self.ped_ns and not self.ped_ns_served:
                self.state = State.PED_NS_WALK
                self.timer = WALK_TIME
                self.ped_ns_served = True
                self.log("Pedestrian NS crossing - all cars stop")
            else:
                self.state = State.NS_YELLOW
                self.timer = self.yellow
        elif self.state == State.PED_NS_WALK:
            self.state = State.NS_YELLOW
            self.timer = self.yellow
        elif self.state == State.NS_YELLOW:
            self.state = State.ALL_RED1
            self.timer = self.allred
        elif self.state == State.ALL_RED1:
            self.state = State.EW_GREEN
            self.timer = self.green_ew
            self.ped_ns = False
            self.ped_ns_served = False
        elif self.state == State.EW_GREEN:
            # Check if emergency mode just ended
            if self.emergency_ew:
                self.emergency_ew = False
                self.log("Emergency EW completed - resuming normal operation")
                self.state = State.EW_YELLOW
                self.timer = self.yellow
            elif self.ped_ew and not self.ped_ew_served:
                self.state = State.PED_EW_WALK
                self.timer = WALK_TIME
                self.ped_ew_served = True
                self.log("Pedestrian EW crossing - all cars stop")
            else:
                self.state = State.EW_YELLOW
                self.timer = self.yellow
        elif self.state == State.PED_EW_WALK:
            self.state = State.EW_YELLOW
            self.timer = self.yellow
        elif self.state == State.EW_YELLOW:
            self.state = State.ALL_RED2
            self.timer = self.allred
        elif self.state == State.ALL_RED2:
            self.state = State.NS_GREEN
            self.timer = self.green_ns
            self.ped_ew = False
            self.ped_ew_served = False
        else:
            self.state = State.NS_GREEN
            self.timer = self.green_ns

    def toggle_night(self):
        with self.lock:
            self.night_mode = not self.night_mode
            if self.night_mode:
                self.log("Night mode ON: blinking NS yellow")
            else:
                self.state = State.ALL_RED2
                self.timer = self.allred
                self.log("Night mode OFF: returning to normal cycle")
    
    def toggle_rain(self):
        with self.lock:
            self.rain_mode = not self.rain_mode
            if self.rain_mode:
                self.log("Rain mode ON: extended yellow & clearance times")
            else:
                self.log("Rain mode OFF: normal timing restored")

    def press_ped_ns(self):
        with self.lock:
            if not self.ped_ns:
                self.ped_ns = True
                self.log("Pedestrian NS requested")

    def press_ped_ew(self):
        with self.lock:
            if not self.ped_ew:
                self.ped_ew = True
                self.log("Pedestrian EW requested")

    def press_emergency_ns(self):
        with self.lock:
            if not self.emergency_ns and not self.emergency_ew:
                self.emergency_ns = True
                self.state = State.NS_GREEN
                self.timer = 8
                self.log("🚨 EMERGENCY: NS GREEN activated for 8 seconds")

    def press_emergency_ew(self):
        with self.lock:
            if not self.emergency_ns and not self.emergency_ew:
                self.emergency_ew = True
                self.state = State.EW_GREEN
                self.timer = 8
                self.log("🚨 EMERGENCY: EW GREEN activated for 8 seconds")

    def log(self, text):
        with self.lock:
            timestamp = datetime.now().strftime("%H:%M:%S")
            self.logs.append(f"[{timestamp}] {text}")
            if len(self.logs) > 50:
                self.logs.pop(0)

    def get_state(self):
        with self.lock:
            # Calculate max_timer based on current state and active timing values
            max_timer = max(self.green_ns, self.green_ew)
            if self.state in (State.NS_YELLOW, State.EW_YELLOW):
                max_timer = self.yellow
            elif self.state in (State.ALL_RED1, State.ALL_RED2):
                max_timer = self.allred
            elif self.state in (State.PED_NS_WALK, State.PED_EW_WALK):
                max_timer = WALK_TIME
            
            return {
                'state': self.state.name,
                'timer': self.timer,
                'max_timer': max_timer,
                'night_mode': self.night_mode,
                'rain_mode': self.rain_mode,
                'blink_on': self.blink_on,
                'ped_ns': self.ped_ns,
                'ped_ew': self.ped_ew,
                'emergency_ns': self.emergency_ns,
                'emergency_ew': self.emergency_ew,
                'logs': self.logs[-10:]
            }

# Global controller
controller = TrafficController()

# Simulation thread
def run_simulation():
    while controller.running:
        controller.tick()
        time.sleep(TICK_MS / 1000.0)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/state')
def get_state():
    return jsonify(controller.get_state())

@app.route('/api/ped-ns', methods=['POST'])
def ped_ns():
    controller.press_ped_ns()
    return jsonify({"status": "ok"})

@app.route('/api/ped-ew', methods=['POST'])
def ped_ew():
    controller.press_ped_ew()
    return jsonify({"status": "ok"})

@app.route('/api/emergency-ns', methods=['POST'])
def emergency_ns():
    controller.press_emergency_ns()
    return jsonify({"status": "ok"})

@app.route('/api/emergency-ew', methods=['POST'])
def emergency_ew():
    controller.press_emergency_ew()
    return jsonify({"status": "ok"})

@app.route('/api/toggle-night', methods=['POST'])
def toggle_night():
    controller.toggle_night()
    return jsonify({"status": "ok"})

@app.route('/api/toggle-rain', methods=['POST'])
def toggle_rain():
    controller.toggle_rain()
    return jsonify({"status": "ok"})

if __name__ == '__main__':
    # Start simulation thread
    sim_thread = threading.Thread(target=run_simulation, daemon=True)
    sim_thread.start()
    
    # Run Flask app - use environment port for deployment, fallback to 8000 locally
    import os
    port = int(os.environ.get('PORT', 8000))
    app.run(host='0.0.0.0', port=port, debug=False, threaded=True)

