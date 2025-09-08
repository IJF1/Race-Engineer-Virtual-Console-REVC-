# Race-Engineer-Virtual-Console-REVC-

> An interactive Formula 1 tyre degradation and lap time simulator, built with Python, Tkinter, and Matplotlib.  
> Models tyre physics, fuel effects, pit stops, and driver behaviour for a look at F1 tyre management and race strategy.

---

## Features


- **Interactive Controls:**  
  Simulation, pit stops, and driver mode
- **Physics-Based Tyre Model:**  
  - Wear increases with compound, temperature, and driver aggression  
  - Grip reduces gradually until a "cliff point," after which lap times rise sharply  
  - Compounds: Soft, Medium, Hard, each with unique wear profiles
- **Lap Time Simulation:**  
  - Base lap time adjusted by fuel load (heavier = slower), grip penalty (degradation/overheating), random variation for realism
- **Race Engineering Tools:**  
  - Pit stops reset tyres, logged & marked on charts  
  - Driver mode (Push / Normal / Save) influences wear vs performance  
  - Weather model adjusts track temperature and tyre behaviour
- **Data Export & Visualisation:**  
  - Live plots for grip, tyre temp, and lap time  
  - Pit stop markers on graphs, labelled by tyre compound  
  - CSV export of full stint data to `~/Downloads/`  
  - Graph export to PNG

---



## Screenshots

<img width="1916" height="1020" alt="image" src="https://github.com/user-attachments/assets/a40260c8-f552-4eb3-ba81-e3d7a208c556" />


---

---

## How to Run

1) Clone this repository:  [https://github.com/IJF1/Race-Engineer-Virtual-Console-REVC.git](https://github.com/IJF1/Race-Engineer-Virtual-Console-REVC-.git)
2) Install requirements , MATPLOTLIB may be required - Copy this (pip install matplotlib) into CMD ,TKinter is pre-installed on Python
3) Run the simulator
4) Please refer to the short video in this repository on how to use the application
5) When a CSV file is saved it is saved to downloads as "f1_simulation_laps_{timestamp}.csv" , The CSV file contains lap, Lap Time,Tyre Compound, Tyre wear, Tyre temp temperature,and Fuel load for the simulation that has been run



---

## Skills Demonstrated

- **Applied Physics & Simulation:**  
  Tyre wear/temperature/grip model inspired by real F1 behaviour; Fuel load effect.
- **Software Engineering:**  
  Modular OOP(Object Oriented Programming) with `CarState` and `TyreCompound` classes; Tkinter GUI development; MATPLOTLIb.
- **Data Visualisation:**  
  Lap telemetry with Matplotlib; CSV export for strategy analysis.
- **Motorsport Engineering Concepts:**  
  Pit strategy and tyre choice trade-offs; Driver mode mapped to performance; Track-specific degradation rates (Monza, Silverstone, Monaco).

---


##  Future Development

- Weather transitions (rain, wet tyres)
- ERS/DRS modelling for lap time deltas
- Multi-car race simulation for strategy comparison ( Merging with Race Strategy Simulator)
- Track database expansion with FIA telemetry-inspired parameters
- **Use of Fast F1 library to have real time and accurate Data**

---

## Author

**Imaad Javaid**  
 [Imaad.Javaid@outlook.com](mailto:Imaad.Javaid@outlook.com) 

[![LinkedIn](https://img.shields.io/badge/LinkedIn-0077B5?style=for-the-badge&logo=linkedin&logoColor=white)](https://linkedin.com/in/imaad-javaid-854941369)  
[![GitHub](https://img.shields.io/badge/GitHub-181717?style=for-the-badge&logo=github&logoColor=white)](https://github.com/IJF1)
