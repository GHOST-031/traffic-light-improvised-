# traffic_sim.py
import tkinter as tk
from enum import Enum, auto
# Configuration (tweakable)-
TICK_MS = 1000  # 1-second tick
DEFAULT_GREEN = 20
DEFAULT_YELLOW = 3
DEFAULT_ALLRED = 1
WALK_TIME = 7  # pedestrian walk time extension
PED_EXTENSION = 5  # extra seconds added to green when pedestrian requests

# State definitions
class State(Enum):
    NS_GREEN = auto()
    NS_YELLOW = auto()
    ALL_RED1 = auto()
    EW_GREEN = auto()
    EW_YELLOW = auto()
    ALL_RED2 = auto()
    PED_NS_WALK = auto()  # Pedestrian crossing NS (all cars red)
    PED_EW_WALK = auto()  # Pedestrian crossing EW (all cars red)
    NIGHT = auto()  # used for blinking
# Simulator
class TrafficController:
    def __init__(self, ui):
        self.ui = ui
        self.state = State.NS_GREEN
        self.timer = DEFAULT_GREEN
        self.green_ns = DEFAULT_GREEN
        self.green_ew = DEFAULT_GREEN
        self.yellow = DEFAULT_YELLOW
        self.allred = DEFAULT_ALLRED
        # Requests
        self.ped_ns = False
        self.ped_ew = False
        self.ped_ns_served = False  # track if pedestrian already got extension
        self.ped_ew_served = False
        self.emergency_ns = False
        self.emergency_ew = False
        self.night_mode = False
        # For blinking in night mode
        self.blink_on = True
        self.blink_counter = 0
        # run
        self.running = True

    def tick(self):
        if not self.running:
            return

        if self.night_mode:
            # Night mode handled separately
            self.blink_counter += 1
            if self.blink_counter >= 1:  # blink rate 1 second
                self.blink_on = not self.blink_on
                self.blink_counter = 0
            self.ui.draw_state(self.state, self.timer, blink_on=self.blink_on)
            # stay in night state until turned off
            self.ui.root.after(TICK_MS, self.tick)
            return

        # Decrement timer if > 0
        if self.timer > 0:
            self.timer -= 1
        if self.state == State.NS_GREEN and self.emergency_ew:
            # force go to yellow now (if not already in yellow)
            self.timer = min(self.timer, 1)  # finish current tick then yellow
        if self.state == State.EW_GREEN and self.emergency_ns:
            self.timer = min(self.timer, 1)

        # When timer hits 0, move to next state
        if self.timer <= 0:
            self._advance_state()
        # Update UI
        self.ui.draw_state(self.state, self.timer)

        # schedule next tick
        self.ui.root.after(TICK_MS, self.tick)

    def _advance_state(self):
        # Basic transitions with emergency/pedestrian checks
        if self.state == State.NS_GREEN:
            # Check if pedestrian requested crossing
            if self.ped_ns and not self.ped_ns_served:
                # Go to pedestrian crossing phase
                self.state = State.PED_NS_WALK
                self.timer = WALK_TIME
                self.ped_ns_served = True
                self.ui.log("Pedestrian NS crossing - all cars stop")
            else:
                # Normal: go to yellow
                self.state = State.NS_YELLOW
                self.timer = self.yellow
        elif self.state == State.PED_NS_WALK:
            # After pedestrian crossing, go to yellow
            self.state = State.NS_YELLOW
            self.timer = self.yellow
        elif self.state == State.NS_YELLOW:
            self.state = State.ALL_RED1
            self.timer = self.allred
        elif self.state == State.ALL_RED1:
            # if emergency for EW is active, give EW green; else normal
            self.state = State.EW_GREEN
            # If emergency EW requested, give at least minimal green
            self.timer = self.green_ew
            # reset emergency flag for EW (we grant it)
            self.emergency_ew = False
            # clear pedestrian NS
            self.ped_ns = False
            self.ped_ns_served = False
        elif self.state == State.EW_GREEN:
            # Check if pedestrian requested crossing
            if self.ped_ew and not self.ped_ew_served:
                # Go to pedestrian crossing phase
                self.state = State.PED_EW_WALK
                self.timer = WALK_TIME
                self.ped_ew_served = True
                self.ui.log("Pedestrian EW crossing - all cars stop")
            else:
                # Normal: go to yellow
                self.state = State.EW_YELLOW
                self.timer = self.yellow
        elif self.state == State.PED_EW_WALK:
            # After pedestrian crossing, go to yellow
            self.state = State.EW_YELLOW
            self.timer = self.yellow
        elif self.state == State.EW_YELLOW:
            self.state = State.ALL_RED2
            self.timer = self.allred
        elif self.state == State.ALL_RED2:
            self.state = State.NS_GREEN
            self.timer = self.green_ns
            self.emergency_ns = False
            self.ped_ew = False
            self.ped_ew_served = False
        else:
            # fallback
            self.state = State.NS_GREEN
            self.timer = self.green_ns

    # Control methods called by UI
    def toggle_night(self):
        self.night_mode = not self.night_mode
        if self.night_mode:
            # go to NIGHT pseudo-state, but keep FSM paused
            self.prev_state = self.state
            self.state = State.NIGHT
            self.ui.log("Night mode ON: blinking NS yellow")
        else:
            # resume safely: go to all-red then continue
            self.state = State.ALL_RED2
            self.timer = self.allred
            self.ui.log("Night mode OFF: returning to normal cycle")

    def press_ped_ns(self):
        if not self.ped_ns:
            self.ped_ns = True
            self.ui.log("Pedestrian NS requested")
            self.ui.highlight_ped_button("ns")

    def press_ped_ew(self):
        if not self.ped_ew:
            self.ped_ew = True
            self.ui.log("Pedestrian EW requested")
            self.ui.highlight_ped_button("ew")

    def press_emergency_ns(self):
        # Request green for NS as soon as safe
        self.emergency_ns = True
        self.ui.log("EMERGENCY: request NS priority")
        # If currently EW_GREEN, shorten timer to force yellow
        if self.state == State.EW_GREEN:
            self.timer = min(self.timer, 1)

    def press_emergency_ew(self):
        self.emergency_ew = True
        self.ui.log("EMERGENCY: request EW priority")
        if self.state == State.NS_GREEN:
            self.timer = min(self.timer, 1)

    def set_running(self, flag: bool):
        self.running = flag
# UI
class TrafficUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Traffic Light Controller - Software Simulation")
        self.root.configure(bg="#2c3e50")
        self.controller = TrafficController(self)
        
        # Emergency mode toggle
        self.emergency_mode = False

        # UI layout
        main_frame = tk.Frame(root, bg="#2c3e50")
        main_frame.pack(padx=15, pady=15)

        # Canvas with better styling
        canvas_frame = tk.Frame(main_frame, bg="#34495e", relief="ridge", borderwidth=3)
        canvas_frame.grid(row=0, column=0, rowspan=8, padx=10, pady=10, sticky="nsew")
        
        canvas = tk.Canvas(canvas_frame, width=420, height=280, bg="#1a1a2e", highlightthickness=0)
        canvas.pack(padx=5, pady=5)
        self.canvas = canvas
        # Controls with better styling
        ctrl_frame = tk.Frame(main_frame, bg="#34495e", relief="ridge", borderwidth=3)
        ctrl_frame.grid(row=0, column=1, sticky="n", padx=10, pady=10)
        
        # Add padding inside control frame
        inner_ctrl = tk.Frame(ctrl_frame, bg="#34495e")
        inner_ctrl.pack(padx=10, pady=10)

        # Title label
        title_label = tk.Label(inner_ctrl, text="Traffic Control Panel", 
                              font=("Helvetica", 14, "bold"), 
                              bg="#34495e", fg="#ecf0f1")
        title_label.pack(anchor="w", pady=(0, 10))

        self.lbl_state = tk.Label(inner_ctrl, text="State: ", 
                                  font=("Helvetica", 12), 
                                  bg="#34495e", fg="#3498db")
        self.lbl_state.pack(anchor="w", pady=2)

        self.lbl_timer = tk.Label(inner_ctrl, text="Timer: ", 
                                  font=("Helvetica", 12), 
                                  bg="#34495e", fg="#3498db")
        self.lbl_timer.pack(anchor="w", pady=2)
        
        # Separator
        tk.Frame(inner_ctrl, height=2, bg="#7f8c8d").pack(fill="x", pady=8)

        # Night mode button - black text on white background
        self.night_btn = tk.Button(inner_ctrl, text="🌙 Night Mode", 
                                   command=self.controller.toggle_night,
                                   font=("Helvetica", 11, "bold"),
                                   bg="#ffffff", fg="#000000",
                                   activebackground="#ffffff",
                                   activeforeground="#000000",
                                   highlightthickness=0,
                                   relief="solid", borderwidth=2,
                                   cursor="hand2",
                                   padx=10, pady=8)
        self.night_btn.pack(fill="x", pady=4)

        # Pedestrian buttons with icons - black text on white background
        tk.Label(inner_ctrl, text="Pedestrian Crossing", 
                font=("Helvetica", 10, "bold"), 
                bg="#34495e", fg="#ecf0f1").pack(anchor="w", pady=(8, 4))
        
        self.ped_ns_btn = tk.Button(inner_ctrl, text="🚶 North-South", 
                                    command=self.controller.press_ped_ns,
                                    font=("Helvetica", 11, "bold"),
                                    bg="#ffffff", fg="#000000",
                                    activebackground="#ffffff",
                                    activeforeground="#000000",
                                    highlightthickness=0,
                                    relief="solid", borderwidth=2,
                                    cursor="hand2",
                                    padx=10, pady=8)
        self.ped_ns_btn.pack(fill="x", pady=2)
        
        self.ped_ew_btn = tk.Button(inner_ctrl, text="🚶 East-West", 
                                    command=self.controller.press_ped_ew,
                                    font=("Helvetica", 11, "bold"),
                                    bg="#ffffff", fg="#000000",
                                    activebackground="#ffffff",
                                    activeforeground="#000000",
                                    highlightthickness=0,
                                    relief="solid", borderwidth=2,
                                    cursor="hand2",
                                    padx=10, pady=8)
        self.ped_ew_btn.pack(fill="x", pady=2)

        # Emergency toggle button - black text on white background
        tk.Frame(inner_ctrl, height=2, bg="#7f8c8d").pack(fill="x", pady=8)
        
        self.emergency_toggle_btn = tk.Button(inner_ctrl, text="🚨 Show Emergency Controls", 
                                              command=self.toggle_emergency_mode,
                                              font=("Helvetica", 10, "bold"),
                                              bg="#ffffff", fg="#000000",
                                              activebackground="#ffffff",
                                              activeforeground="#000000",
                                              highlightthickness=0,
                                              relief="solid", borderwidth=2,
                                              cursor="hand2",
                                              padx=10, pady=10)
        self.emergency_toggle_btn.pack(fill="x", pady=4)

        # Emergency buttons frame (initially hidden) - black text on white background
        self.emergency_frame = tk.Frame(inner_ctrl, bg="#34495e")
        
        tk.Label(self.emergency_frame, text="Emergency Override", 
                font=("Helvetica", 9, "bold"), 
                bg="#34495e", fg="#ff6b6b").pack(anchor="w", pady=(4, 2))
        
        self.emg_ns_btn = tk.Button(self.emergency_frame, text="⚠️ Emergency NS", 
                                    command=self.controller.press_emergency_ns,
                                    font=("Helvetica", 10, "bold"),
                                    bg="#ffffff", fg="#000000",
                                    activebackground="#ffffff",
                                    activeforeground="#000000",
                                    highlightthickness=0,
                                    relief="solid", borderwidth=2,
                                    cursor="hand2",
                                    padx=10, pady=8)
        self.emg_ns_btn.pack(fill="x", pady=2)
        
        self.emg_ew_btn = tk.Button(self.emergency_frame, text="⚠️ Emergency EW", 
                                    command=self.controller.press_emergency_ew,
                                    font=("Helvetica", 10, "bold"),
                                    bg="#ffffff", fg="#000000",
                                    activebackground="#ffffff",
                                    activeforeground="#000000",
                                    highlightthickness=0,
                                    relief="solid", borderwidth=2,
                                    cursor="hand2",
                                    padx=10, pady=8)
        self.emg_ew_btn.pack(fill="x", pady=2)

        # Logging box with better styling
        tk.Frame(inner_ctrl, height=2, bg="#7f8c8d").pack(fill="x", pady=8)
        tk.Label(inner_ctrl, text="System Log", 
                font=("Helvetica", 10, "bold"), 
                bg="#34495e", fg="#ecf0f1").pack(anchor="w", pady=(0, 4))
        
        log_frame = tk.Frame(inner_ctrl, bg="#1a1a2e", relief="sunken", borderwidth=2)
        log_frame.pack(pady=2)
        
        self.logbox = tk.Text(log_frame, height=10, width=30,
                             bg="#1a1a2e", fg="#2ecc71",
                             font=("Courier", 9),
                             relief="flat",
                             insertbackground="#2ecc71")
        self.logbox.pack(padx=2, pady=2)
        self.log("✓ Simulator started")
        self.log("✓ All systems operational")

        # Draw initial lights
        self.draw_state(self.controller.state, self.controller.timer)

        # start ticking
        self.root.after(TICK_MS, self.controller.tick)

        # close handling
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def toggle_emergency_mode(self):
        """Toggle emergency controls visibility"""
        self.emergency_mode = not self.emergency_mode
        if self.emergency_mode:
            self.emergency_frame.pack(fill="x", pady=4)
            self.emergency_toggle_btn.config(text="🚨 Hide Emergency Controls")
            self.log("⚠️  Emergency controls activated")
        else:
            self.emergency_frame.pack_forget()
            self.emergency_toggle_btn.config(text="🚨 Show Emergency Controls")
            self.log("✓ Emergency controls hidden")

    def highlight_ped_button(self, direction):
        """Visually indicate pedestrian button press"""
        if direction == "ns":
            self.ped_ns_btn.config(bg="#ffd700", fg="#000000")
            self.root.after(2000, lambda: self.ped_ns_btn.config(bg="#ffffff", fg="#000000"))
        else:
            self.ped_ew_btn.config(bg="#ffd700", fg="#000000")
            self.root.after(2000, lambda: self.ped_ew_btn.config(bg="#ffffff", fg="#000000"))

    def on_close(self):
        self.controller.set_running(False)
        self.root.destroy()

    def log(self, text):
        self.logbox.insert("end", text + "\n")
        self.logbox.see("end")

    def draw_light(self, x, y, r, color, outline_color="#2c3e50"):

        self.canvas.create_oval(x - r + 2, y - r + 2, x + r + 2, y + r + 2, 
                               fill="#000000", outline="")
        # Light
        return self.canvas.create_oval(x - r, y - r, x + r, y + r, 
                                      fill=color, outline=outline_color, width=3)

    def draw_walk_signal(self, x, y, active=False):
        """Draw pedestrian walk signal"""
        color = "#00ff00" if active else "#1a3a1a"
        text_color = "#ffffff" if active else "#2a2a2a"
        # Box
        self.canvas.create_rectangle(x - 25, y - 15, x + 25, y + 15, 
                                    fill=color, outline="#2c3e50", width=2)
        # Text
        self.canvas.create_text(x, y, text="WALK", 
                               font=("Arial", 10, "bold"), fill=text_color)

    def draw_state(self, state: State, timer: int, blink_on=True):
        self.canvas.delete("all")
        
        # Add title
        self.canvas.create_text(210, 20, text="Traffic Light Simulation", 
                               font=("Helvetica", 16, "bold"), fill="#ecf0f1")
        
        # positions
        # NS stack (left), EW stack (right)
        ns_x, ns_y = 100, 80
        ew_x, ew_y = 320, 80
        r = 22
        spacing = 55

        # default off colors (darker for better contrast)
        off_colors = {"red": "#3d0000", "yellow": "#3d3300", "green": "#003d00"}

        # decide colors based on state
        ns = {"R": off_colors["red"], "Y": off_colors["yellow"], "G": off_colors["green"]}
        ew = {"R": off_colors["red"], "Y": off_colors["yellow"], "G": off_colors["green"]}

        # Pedestrian walk signals
        ns_walk = False
        ew_walk = False

        if state == State.NIGHT:
            # NS blinking yellow, EW red
            ns["R"] = off_colors["red"]
            ns["G"] = off_colors["green"]
            ns["Y"] = "#ffff00" if blink_on else off_colors["yellow"]
            ew["R"] = "#ff0000"
            ew["Y"] = off_colors["yellow"]
            ew["G"] = off_colors["green"]
            self.lbl_state.config(text="State: NIGHT (blinking)")
        else:
            self.lbl_state.config(text=f"State: {state.name}")
            if state == State.NS_GREEN:
                ns["G"] = "#00ff00"
                ns["R"] = off_colors["red"]
                ew["R"] = "#ff0000"
                ew["G"] = off_colors["green"]
            elif state == State.PED_NS_WALK:
                # All lights red, pedestrians crossing NS
                ns["R"] = "#ff0000"
                ew["R"] = "#ff0000"
                ns_walk = True
            elif state == State.NS_YELLOW:
                ns["Y"] = "#ffff00"
                ew["R"] = "#ff0000"
            elif state == State.EW_GREEN:
                ew["G"] = "#00ff00"
                ew["R"] = off_colors["red"]
                ns["R"] = "#ff0000"
                ns["G"] = off_colors["green"]
            elif state == State.PED_EW_WALK:
                # All lights red, pedestrians crossing EW
                ns["R"] = "#ff0000"
                ew["R"] = "#ff0000"
                ew_walk = True
            elif state == State.EW_YELLOW:
                ew["Y"] = "#ffff00"
                ns["R"] = "#ff0000"
            elif state == State.ALL_RED1 or state == State.ALL_RED2:
                ns["R"] = "#ff0000"
                ew["R"] = "#ff0000"

        # Draw traffic light housings
        # NS housing
        self.canvas.create_rectangle(ns_x - 35, ns_y - 30, ns_x + 35, ns_y + 2 * spacing + 30,
                                    fill="#2c3e50", outline="#34495e", width=3)
        # EW housing
        self.canvas.create_rectangle(ew_x - 35, ew_y - 30, ew_x + 35, ew_y + 2 * spacing + 30,
                                    fill="#2c3e50", outline="#34495e", width=3)

        # draw NS (vertical)
        self.draw_light(ns_x, ns_y, r, ns["R"])
        self.draw_light(ns_x, ns_y + spacing, r, ns["Y"])
        self.draw_light(ns_x, ns_y + 2 * spacing, r, ns["G"])

        # label NS/EW
        self.canvas.create_text(ns_x, ns_y + 2 * spacing + 45, text="North-South", 
                               font=("Arial", 11, "bold"), fill="#ecf0f1")

        # draw EW (vertical)
        self.draw_light(ew_x, ew_y, r, ew["R"])
        self.draw_light(ew_x, ew_y + spacing, r, ew["Y"])
        self.draw_light(ew_x, ew_y + 2 * spacing, r, ew["G"])
        self.canvas.create_text(ew_x, ew_y + 2 * spacing + 45, text="East-West", 
                               font=("Arial", 11, "bold"), fill="#ecf0f1")

        # Draw pedestrian walk signals
        self.draw_walk_signal(ns_x, ns_y + 2 * spacing + 75, ns_walk)
        self.draw_walk_signal(ew_x, ew_y + 2 * spacing + 75, ew_walk)

        # timer & requests display with better styling
        self.lbl_timer.config(text=f"Timer: {timer}s")
        
        # Status bar at bottom
        reqs = []
        if self.controller.ped_ns:
            reqs.append("🚶 Ped(NS)")
        if self.controller.ped_ew:
            reqs.append("🚶 Ped(EW)")
        if self.controller.emergency_ns:
            reqs.append("⚠️ EMG(NS)")
        if self.controller.emergency_ew:
            reqs.append("⚠️ EMG(EW)")
        if self.controller.night_mode:
            reqs.append("🌙 Night")
        
        status_text = "Active: " + (", ".join(reqs) if reqs else "Normal operation")
        self.canvas.create_rectangle(10, 250, 410, 270, fill="#34495e", outline="#2c3e50", width=2)
        self.canvas.create_text(210, 260, text=status_text, 
                               font=("Arial", 10, "bold"), fill="#ecf0f1")
# Run
def main():
    root = tk.Tk()
    ui = TrafficUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
