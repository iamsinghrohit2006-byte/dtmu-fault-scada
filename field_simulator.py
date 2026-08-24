import json
import os
from datetime import datetime

STATE_FILE = "grid_state.json"
FEEDERS = ["Feeder-1", "Feeder-2", "Feeder-3"]
PHASES = ["R-Phase", "Y-Phase", "B-Phase"]

def load_state():
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r") as f:
                data = json.load(f)
                if "faults" in data and isinstance(data["faults"], list):
                    return data
        except Exception:
            pass
    return {"faults": []}

def save_state(state):
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=2)

def print_status(faults):
    print("\n" + "=" * 55)
    if not faults:
        print("🟢 GRID STATUS: ALL 9 WIRES INTACT (HEALTHY)")
    else:
        print(f"🚨 ACTIVE FAULTS: {len(faults)} WIRE(S) SEVERED")
        for i, f in enumerate(faults, 1):
            print(f"   {i}. {f['feeder']} [{f['phase']}] -> Cut at {f['distance_meters']:.1f} meters")
    print("=" * 55)

def main():
    while True:
        state = load_state()
        faults = state.get("faults", [])
        print_status(faults)

        print("\nCommands:")
        print("  1. Cut a Wire (Add to broken lines)")
        print("  2. Repair a Single Wire")
        print("  3. Restore ALL Wires (Reset Grid)")
        print("  4. Exit")

        choice = input("\nSelect Option (1/2/3/4): ").strip()

        if choice == "1":
            print("\nSelect Feeder:")
            print("  1. Feeder-1 | 2. Feeder-2 | 3. Feeder-3")
            f_in = input("Feeder (1/2/3): ").strip()
            f_idx = int(f_in) - 1 if f_in in ["1", "2", "3"] else 0

            print("\nSelect Phase:")
            print("  1. R-Phase | 2. Y-Phase | 3. B-Phase")
            p_in = input("Phase (1/2/3 or R/Y/B): ").strip().upper()
            if p_in in ["1", "R"]:
                p_idx = 0
            elif p_in in ["2", "Y"]:
                p_idx = 1
            elif p_in in ["3", "B"]:
                p_idx = 2
            else:
                p_idx = 0

            d_in = input("Cut Distance from DT (10 to 490 m): ").strip()
            dist = float(d_in) if d_in else 150.0

            feeder_name = FEEDERS[f_idx]
            phase_name = PHASES[p_idx]

            # Remove duplicate if same wire already cut
            faults = [f for f in faults if not (f["feeder"] == feeder_name and f["phase"] == phase_name)]
            faults.append({
                "feeder": feeder_name,
                "phase": phase_name,
                "distance_meters": dist,
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            })

            state["faults"] = faults
            save_state(state)
            print(f"\n[OK] CUT CONFIRMED: {feeder_name} {phase_name} at {dist:.1f} m")

        elif choice == "2":
            if not faults:
                print("\nNo broken wires to repair.")
                continue
            for idx, f in enumerate(faults, 1):
                print(f"  {idx}. {f['feeder']} - {f['phase']}")
            r_in = input("Enter wire number to repair: ").strip()
            if r_in.isdigit() and 1 <= int(r_in) <= len(faults):
                repaired = faults.pop(int(r_in) - 1)
                state["faults"] = faults
                save_state(state)
                print(f"\n[OK] REPAIRED: {repaired['feeder']} {repaired['phase']}")

        elif choice == "3":
            state["faults"] = []
            save_state(state)
            print("\n[OK] All wires restored to intact.")

        elif choice == "4":
            break

if __name__ == "__main__":
    main()