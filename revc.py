import tkinter as tk
from tkinter import ttk, messagebox
from tkinter.filedialog import asksaveasfilename
import matplotlib
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import numpy as np
import random
import os
import csv
from datetime import datetime

#TRACK DEFINITIONS 
TRACKS = {
    "Monza": {
        "soft":    {"base_time": 81.5, "wear_rate": 4.2},
        "medium":  {"base_time": 82.1, "wear_rate": 1.1},
        "hard":    {"base_time": 83.0, "wear_rate": 0.6},
        "track_variation": 1.1
    },
    "Silverstone": {
        "soft":    {"base_time": 87.8, "wear_rate": 3.6},
        "medium":  {"base_time": 88.5, "wear_rate": 1.0},
        "hard":    {"base_time": 89.8, "wear_rate": 0.5},
        "track_variation": 1.2
    },
    "Monaco": {
        "soft":    {"base_time": 73.2, "wear_rate": 5.0},
        "medium":  {"base_time": 74.3, "wear_rate": 1.6},
        "hard":    {"base_time": 75.0, "wear_rate": 0.8},
        "track_variation": 1.4
    }
}

# Tyre Models & Degradation
class TyreCompound:
    """
    Each compound has:
     - base_wear_rate: how fast it wears naturally
     - temp_optimal: temperature where it performs best
     - cliff_point: threshold wear value (0-1 scale) where tyre 'falls off a cliff'
    """
    def __init__(self, name, base_wear_rate, temp_optimal, cliff_point):
        self.name = name
        self.base_wear_rate = base_wear_rate
        self.temp_optimal = temp_optimal
        self.cliff_point = cliff_point
    def wear_rate(self, temp, track_wear_rate):
        temp_delta = abs(temp - self.temp_optimal)
        rate = self.base_wear_rate * (1 + 0.02 * temp_delta)
        return rate * track_wear_rate
    def grip(self, wear):
        if wear < self.cliff_point:
            return 1.0 - wear / self.cliff_point * 0.25
        else:
            return 0.75 - (wear - self.cliff_point) * 2
# Create three tyre objects
SOFT = TyreCompound('soft', base_wear_rate=0.03, temp_optimal=95, cliff_point=0.7)
MEDIUM = TyreCompound('medium', base_wear_rate=0.022, temp_optimal=92, cliff_point=0.85)
HARD = TyreCompound('hard', base_wear_rate=0.017, temp_optimal=88, cliff_point=0.9)
TYRE_OPTIONS = [SOFT, MEDIUM, HARD]

# --- Car & Simulation State ---
class CarState:
    def __init__(self, track="Monza"):
        self.track = track
        self.reset()
    def reset(self):
        self.tyre = SOFT
        self.tyre_wear = 0.0  # 0 = fresh, 1 = fully worn
        self.fuel_load = 100.0  # kg starting fuel
        self.tyre_temp = self.tyre.temp_optimal
        self.laps = []      # stores lap history (dict per lap)
        self.pit_stops = [] # lap numbers when pitting

    def simulate_lap(self, lap_number, weather, driver_mode):
        """
        Simulates one lap with current conditions.
        Physics:
        - Tyre temp changes depending on driving mode + weather
        - Tyre wear increases depending on temp, compound, driving style
        - Lap time = base + fuel effect + tyre grip effect + randomness
        """

        # Driver pushes harder ? higher temp; saves ? cooler tyre
        temp_adj = {"push": 2, "save": -2, "normal": 0}[driver_mode]
        # Weather influences temperature (difference from optimal)
        weather_adj = (weather['track_temp'] - self.tyre.temp_optimal) * 0.1

        # Update tyre temperature
        self.tyre_temp += temp_adj + weather_adj + random.uniform(-0.2, 0.2)
        self.tyre_temp = max(60, min(self.tyre_temp, 120))  # clamp to realistic values

        # Base lap time and track-specific wear multipliers
        track_info = TRACKS[self.track]
        base_lap = track_info[self.tyre.name]["base_time"]
        track_wear_rate = track_info[self.tyre.name]["wear_rate"]

        # Increase tyre wear
        wear_incr = self.tyre.wear_rate(self.tyre_temp, track_wear_rate)
        if driver_mode == "push":
            wear_incr *= 1.25  # pushing harder increases wear
        elif driver_mode == "save":
            wear_incr *= 0.75  # saving reduces wear

        self.tyre_wear += wear_incr
        self.tyre_wear = min(1.0, self.tyre_wear)

        # Calculate grip (from TyreCompound model)
        grip = self.tyre.grip(self.tyre_wear)

        # FUEL EFFECT: heavier car = slower
        # Each 1 kg adds ~0.035s
        fuel_effect = 0.035 * self.fuel_load

        # TYRE EFFECT: lower grip = slower (scales up to ~7 sec loss)
        tyre_effect = (1 - grip) * 7

        # RANDOM NOISE: racing always has small fluctuations
        randomness = np.random.normal(0, 0.20)

        # Final lap time model
        lap_time = base_lap + fuel_effect + tyre_effect + randomness

        # Burn some fuel this lap (varies slightly)
        self.fuel_load = max(0, self.fuel_load - random.uniform(2.1, 2.8))

        # Store lap info
        lap_info = {
            'lap': lap_number,
            'lap_time': lap_time,
            'tyre_wear': self.tyre_wear,
            'tyre_temp': self.tyre_temp,
            'fuel_load': self.fuel_load,
            'grip': grip,
            'tyre': self.tyre.name,
        }
        self.laps.append(lap_info)
        return lap_info

    def pit(self, new_tyre):
        """
        Perform a pit stop. Reset tyres and record lap stop happened.
        """
        self.pit_stops.append(len(self.laps) + 1)  # pit taken AFTER current lap
        self.tyre = new_tyre
        self.tyre_wear = 0.0
        self.tyre_temp = new_tyre.temp_optimal


# --- Tkinter UI with Futuristic Dark Theme ---
class REVCApp:
    def __init__(self, root):
        self.root = root
        self.track = tk.StringVar(value="Monza")
        self.car = CarState(track=self.track.get())
        self.weather = {'track_temp': 93}
        self.driver_mode = tk.StringVar(value='normal')
        self.laps_to_simulate = tk.IntVar(value=10)
        self.status_vars = {
            'track': tk.StringVar(),
            'tyre': tk.StringVar(),
            'wear': tk.StringVar(),
            'temp': tk.StringVar(),
            'fuel': tk.StringVar(),
            'lastlap': tk.StringVar(),
            'bestlap': tk.StringVar(),   
            'worstlap': tk.StringVar(), 
        }
        self.colors = {
            'black': "#0c0c0c",
            'dark_gray': "#1a1a1a",
            'neon_blue': "#00e5ff",
            'neon_green': "#39ff14",
            'neon_red': "#ff3b3b",
            'white': "#e0e0e0",
            'button_bg': "#111111",
            'button_fg': "#00e5ff"
        }
        self.setup_style()
        self.setup_ui()
        self.update_status()
    def setup_style(self):
        style = ttk.Style(self.root)
        style.theme_use('clam')
        black = self.colors['black']
        dark_gray = self.colors['dark_gray']
        neon_blue = self.colors['neon_blue']
        neon_green = self.colors['neon_green']
        white = self.colors['white']
        button_bg = self.colors['button_bg']
        button_fg = self.colors['button_fg']
        self.root.configure(bg=black)
        style.configure('TFrame', background=black)
        style.configure('TLabelframe', background=dark_gray, bordercolor=neon_blue, borderwidth=2)
        style.configure('TLabelframe.Label', background=dark_gray, foreground=neon_blue,
                        font=("Bahnschrift SemiBold", 13))
        style.configure('TLabel', background=black, foreground=white, font=("Bahnschrift SemiBold", 10))
        style.configure('Header.TLabel', font=("Bahnschrift SemiBold", 16, "bold"), foreground=neon_green,
                        background=black)
        style.configure('TButton',
                        background=button_bg,
                        foreground=button_fg,
                        font=("Bahnschrift SemiBold", 11, "bold"),
                        borderwidth=1,
                        focusthickness=3,
                        focuscolor=neon_blue,
                        padding=7)
        style.map('TButton',
                  background=[('active', '#00333d'), ('pressed', '#001f26')],
                  foreground=[('active', neon_green), ('pressed', neon_green)])
        style.configure('TCombobox',
                        fieldbackground=dark_gray,
                        background=dark_gray,
                        foreground=white,
                        bordercolor=neon_blue,
                        lightcolor=neon_blue,
                        darkcolor=neon_blue)
        style.map('TCombobox',
                  fieldbackground=[('readonly', dark_gray)],
                  foreground=[('readonly', white)])
    def setup_ui(self):
        c = self.colors
        self.root.title("F1 REVC - Race Engineer Virtual Console")
        ctrl = ttk.Frame(self.root, relief=tk.RAISED, borderwidth=2, padding=10)
        ctrl.pack(side=tk.LEFT, fill=tk.Y, padx=10, pady=10)
        # Track Selection
        ttk.Label(ctrl, text="Select Track", style='Header.TLabel').pack(pady=(0, 10))
        self.track_select = ttk.Combobox(ctrl, values=list(TRACKS.keys()), state="readonly", textvariable=self.track)
        self.track_select.current(0)
        self.track_select.pack(fill=tk.X, pady=(0, 15))
        self.track_select.bind("<<ComboboxSelected>>", self.change_track)
        ttk.Label(ctrl, text=f"Track Temp: {self.weather['track_temp']} degC").pack(pady=(0, 12))
        # Tyre Management
        tyre_frame = ttk.LabelFrame(ctrl, text="Tyre Management")
        tyre_frame.pack(fill=tk.X, pady=8)
        self.tyre_select = ttk.Combobox(tyre_frame, values=[t.name for t in TYRE_OPTIONS], state="readonly")
        self.tyre_select.current(0)
        self.tyre_select.pack(fill=tk.X, pady=6)
        ttk.Button(tyre_frame, text="Change Tyre (Pit)", command=self.pit_stop).pack(fill=tk.X, pady=6)
        # Driver Mode
        mode_frame = ttk.LabelFrame(ctrl, text="Driver Mode")
        mode_frame.pack(fill=tk.X, pady=8)
        for mode in ["normal", "push", "save"]:
            ttk.Radiobutton(mode_frame, text=mode.capitalize(), variable=self.driver_mode, value=mode).pack(anchor='w', padx=6, pady=2)
        # Simulation Control
        sim_frame = ttk.LabelFrame(ctrl, text="Simulation Control")
        sim_frame.pack(fill=tk.X, pady=8)
        ttk.Label(sim_frame, text="Laps to simulate:").pack(anchor='w', padx=6, pady=(6, 2))
        ttk.Entry(sim_frame, textvariable=self.laps_to_simulate, width=6).pack(padx=6, pady=2)
        ttk.Button(sim_frame, text="Simulate Next Lap", command=self.simulate_single_lap).pack(fill=tk.X, padx=6, pady=6)
        ttk.Button(sim_frame, text="Simulate Laps", command=self.simulate_laps).pack(fill=tk.X, padx=6, pady=6)
        ttk.Button(sim_frame, text="Reset Race", command=self.reset_race).pack(fill=tk.X, padx=6, pady=6)
        ttk.Button(sim_frame, text="Save Graphs", command=self.save_graphs).pack(fill=tk.X, padx=6, pady=6)
        ttk.Button(sim_frame, text="Export Laps to CSV", command=self.export_csv).pack(fill=tk.X, padx=6, pady=6)
        # Car Status
        status_frame = ttk.LabelFrame(ctrl, text="Car Status")
        status_frame.pack(fill=tk.X, pady=8)
        row = 0
        status_keys = ['track', 'tyre', 'wear', 'temp', 'fuel', 'lastlap']
        for key in status_keys:
            ttk.Label(status_frame, text=f"{key.capitalize()}:").grid(row=row, column=0, sticky="w", padx=(8, 4), pady=2)
            ttk.Label(status_frame, textvariable=self.status_vars[key], font=("Bahnschrift SemiBold", 10),
                      foreground=c['neon_green']).grid(row=row, column=1, sticky="e", padx=(4, 8))
            row += 1

        ttk.Label(status_frame, text="Bestlap:").grid(row=row, column=0, sticky="w", padx=(8, 4), pady=2)
        ttk.Label(status_frame, textvariable=self.status_vars['bestlap'], font=("Bahnschrift SemiBold", 10),
                  foreground=self.colors['neon_green']).grid(row=row, column=1, sticky="e", padx=(4, 8))
        row += 1
        
        ttk.Label(status_frame, text="Worstlap:").grid(row=row, column=0, sticky="w", padx=(8, 4), pady=2)
        ttk.Label(status_frame, textvariable=self.status_vars['worstlap'], font=("Bahnschrift SemiBold", 10),
                  foreground=self.colors['neon_green']).grid(row=row, column=1, sticky="e", padx=(4, 8))
        row += 1
        # Matplotlib charts
        self.fig = Figure(figsize=(7.5, 6.5), dpi=100, facecolor=c['black'])
        self.ax_grip = self.fig.add_subplot(311, facecolor=c['dark_gray'])
        self.ax_tyre_temp = self.fig.add_subplot(312, facecolor=c['dark_gray'])
        self.ax_laptime = self.fig.add_subplot(313, facecolor=c['dark_gray'])
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.root)
        self.canvas.get_tk_widget().pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        self.update_charts()
    def update_status(self):
        self.status_vars['track'].set(self.car.track)
        self.status_vars['tyre'].set(self.car.tyre.name)
        self.status_vars['wear'].set(f"{self.car.tyre_wear * 100:.1f}%")
        self.status_vars['temp'].set(f"{self.car.tyre_temp:.1f} degC")
        self.status_vars['fuel'].set(f"{self.car.fuel_load:.1f} kg")
        self.status_vars['lastlap'].set(f"{self.car.laps[-1]['lap_time']:.3f} s" if self.car.laps else "-")
        if self.car.laps:
            best_lap = min(lap['lap_time'] for lap in self.car.laps)
            worst_lap = max(lap['lap_time'] for lap in self.car.laps)
            self.status_vars['bestlap'].set(f"{best_lap:.3f} s")
            self.status_vars['worstlap'].set(f"{worst_lap:.3f} s")
        else:
            self.status_vars['bestlap'].set("-")
            self.status_vars['worstlap'].set("-")
    def change_track(self, event=None):
        selected_track = self.track.get()
        self.car.track = selected_track
        self.reset_race()
    def pit_stop(self):
        t_idx = self.tyre_select.current()
        self.car.pit(TYRE_OPTIONS[t_idx])
        self.update_charts()
        self.update_status()
    def simulate_single_lap(self):
        self.car.simulate_lap(
            lap_number=len(self.car.laps) + 1,
            weather=self.weather,
            driver_mode=self.driver_mode.get(),
        )
        self.update_charts()
        self.update_status()
    def simulate_laps(self):
        n = self.laps_to_simulate.get()
        for _ in range(n):
            self.simulate_single_lap()
    def reset_race(self):
        self.car.reset()
        self.update_charts()
        self.update_status()
    def save_graphs(self):
        filename = asksaveasfilename(
            title="Save Graphs As...",
            defaultextension=".png",
            filetypes=[("PNG files", "*.png"), ("All files", "*.*")]
        )
        if filename:
            self.fig.savefig(filename)
    def export_csv(self):
        downloads_folder = os.path.join(os.path.expanduser("~"), "Downloads")
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = os.path.join(downloads_folder, f"f1_simulation_laps_{timestamp}.csv")

        if not self.car.laps:
            messagebox.showinfo("Export Failed", "No lap data available. Run the simulation first!")
            return

        try:
            with open(filename, 'w', newline='') as csvfile:
                writer = csv.writer(csvfile)
                writer.writerow(['Lap', 'Lap Time (s)', 'Tyre Compound', 'Tyre Wear (%)', 'Tyre Temp (degC)', 'Fuel Load (kg)'])
                for lap in self.car.laps:
                    writer.writerow([
                        lap['lap'],
                        f"{lap['lap_time']:.3f}",
                        lap['tyre'].capitalize(),
                        f"{lap['tyre_wear'] * 100:.1f}",
                        f"{lap['tyre_temp']:.1f}",
                        f"{lap['fuel_load']:.1f}"
                    ])
            messagebox.showinfo("Download Complete", f"Lap data saved to:\n{filename}")
            self.status_vars['lastlap'].set(f"CSV exported to: {filename}")
        except Exception as e:
            messagebox.showerror("Export Error", f"Failed to export CSV.\n{e}")
            self.status_vars['lastlap'].set("Error exporting CSV.")
    def update_charts(self):
        laps = [lap['lap'] for lap in self.car.laps]
        grip = [lap['grip'] for lap in self.car.laps]
        tyre_temp = [lap['tyre_temp'] for lap in self.car.laps]
        laptime = [lap['lap_time'] for lap in self.car.laps]
        c = self.colors
        self.ax_grip.clear()
        self.ax_tyre_temp.clear()
        self.ax_laptime.clear()
        self.ax_grip.plot(laps, grip, label='Grip', color=c['neon_blue'], marker='o', markersize=4)
        self.ax_grip.set_ylabel('Grip', color=c['white'], fontsize=10)
        self.ax_grip.tick_params(axis='x', colors=c['white'])
        self.ax_grip.tick_params(axis='y', colors=c['white'])
        self.ax_grip.legend(loc="best", facecolor=c['black'], edgecolor=c['neon_blue'], fontsize=9, labelcolor=c['white'])
        self.ax_grip.grid(True, linestyle='--', alpha=0.4, color=c['neon_blue'])
        self.ax_tyre_temp.plot(laps, tyre_temp, label='Tyre Temp (degC)', color=c['neon_red'], marker='o', markersize=4)
        self.ax_tyre_temp.set_ylabel('Tyre Temp', color=c['white'], fontsize=10)
        self.ax_tyre_temp.tick_params(axis='x', colors=c['white'])
        self.ax_tyre_temp.tick_params(axis='y', colors=c['white'])
        self.ax_tyre_temp.legend(loc="best", facecolor=c['black'], edgecolor=c['neon_red'], fontsize=9, labelcolor=c['white'])
        self.ax_tyre_temp.grid(True, linestyle='--', alpha=0.4, color=c['neon_red'])
        self.ax_laptime.plot(laps, laptime, label='Lap Time (s)', color=c['neon_green'], marker='o', markersize=4)
        self.ax_laptime.set_ylabel('Lap Time', color=c['white'], fontsize=10)
        self.ax_laptime.set_xlabel('Lap', color=c['white'], fontsize=10)
        self.ax_laptime.tick_params(axis='x', colors=c['white'])
        self.ax_laptime.tick_params(axis='y', colors=c['white'])
        self.ax_laptime.legend(loc="best", facecolor=c['black'], edgecolor=c['neon_green'], fontsize=9, labelcolor=c['white'])
        self.ax_laptime.grid(True, linestyle='--', alpha=0.4, color=c['neon_green'])
        if laps:
            xmin, xmax = min(laps), max(laps)
            for ax in [self.ax_grip, self.ax_tyre_temp, self.ax_laptime]:
                ax.set_xlim(xmin - 0.5, xmax + 1.5)
        for stop in self.car.pit_stops:
            for ax in [self.ax_grip, self.ax_tyre_temp, self.ax_laptime]:
                ax.axvline(stop, color="#ffea00", linestyle='--', alpha=0.95, linewidth=2.5)
        for stop in self.car.pit_stops:
            idx = stop - 1
            if 0 <= idx < len(self.car.laps):
                tyre_name = self.car.laps[idx]['tyre']
                for ax in [self.ax_grip, self.ax_tyre_temp, self.ax_laptime]:
                    ylim = ax.get_ylim()
                    ax.text(
                        stop + 0.6,
                        ylim[1] * 0.95,
                        tyre_name.upper(),
                        color="#ffea00",
                        fontsize=10,
                        fontweight='bold',
                        rotation=0,
                        va='top',
                        ha='left',
                        bbox=dict(facecolor="#111", edgecolor="#ffea00", boxstyle='round,pad=0.2', alpha=0.75),
                        clip_on=False,
                        transform=ax.get_xaxis_transform()
                    )
        self.fig.tight_layout()
        self.canvas.draw()

# --- Main Launch ---
if __name__ == "__main__":
    matplotlib.use('TkAgg')
    root = tk.Tk()
    root.state('zoomed')
    app = REVCApp(root)
    root.mainloop()
