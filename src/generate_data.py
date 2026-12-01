import numpy as np
import pandas as pd
import duckdb
from db import DB_PATH

N_MACHINES = 12
N_ANOMALOUS = 5      # só parte das máquinas tem anomalia
N_READINGS = 720     # 180 dias x 4 leituras por dia
SEED = 42


def main():
    rng = np.random.default_rng(SEED)
    ts = pd.date_range("2025-01-01", periods=N_READINGS, freq="6h")
    idx = np.arange(N_READINGS)
    anomalous = set(rng.choice(np.arange(1, N_MACHINES + 1), N_ANOMALOUS, replace=False).tolist())

    frames, events = [], []
    for m in range(1, N_MACHINES + 1):
        temp = rng.normal(65, 4) + rng.normal(0, 2, N_READINGS)
        pressure = rng.normal(30, 2) + rng.normal(0, 1, N_READINGS)
        vibration = rng.uniform(0.15, 0.35) + np.abs(rng.normal(0, 0.07, N_READINGS))
        energy = rng.normal(120, 12) + rng.normal(0, 6, N_READINGS)
        is_anomaly = np.zeros(N_READINGS, dtype=bool)

        if m in anomalous:
            start = int(rng.integers(80, N_READINGS - 45))
            end = start + int(rng.integers(18, 40))
            is_anomaly[start:end + 1] = True
            drift = np.clip((idx - start) / (end - start), 0, 1) * is_anomaly
            temp += is_anomaly * 12 + 8 * drift
            pressure += is_anomaly * 3 + 2 * drift
            vibration += is_anomaly * 0.65 + 0.9 * drift
            energy += is_anomaly * 20 + 25 * drift
            event = (ts[start], "inspection_required", "high" if end - start > 30 else "medium",
                     f"Máquina {m} apresentou aumento de temperatura, pressão e vibração.")
        else:
            event = (ts[int(rng.integers(0, N_READINGS))], "routine_check", "low",
                     f"Máquina {m} passou por verificação de rotina sem anormalidades.")

        events.append({"event_id": m, "machine_id": m, "event_date": event[0],
                       "event_type": event[1], "severity": event[2], "description": event[3]})
        frames.append(pd.DataFrame({
            "timestamp": ts,
            "machine_id": m,
            "machine_type": ["pump", "compressor", "conveyor"][m % 3],
            "factory": f"plant_{1 + (m - 1) // 4}",
            "temperature": temp.round(3),
            "pressure": pressure.round(3),
            "vibration": vibration.round(3),
            "energy_kwh": np.maximum(energy, 0).round(3),
            "is_anomaly": is_anomaly,
        }))

    readings = pd.concat(frames, ignore_index=True)
    events = pd.DataFrame(events)

    DB_PATH.parent.mkdir(exist_ok=True)
    DB_PATH.unlink(missing_ok=True)
    with duckdb.connect(str(DB_PATH)) as con:
        con.register("readings", readings)
        con.register("events", events)
        con.execute("CREATE TABLE sensor_readings AS SELECT * FROM readings")
        con.execute("CREATE TABLE maintenance_events AS SELECT * FROM events")

    print(f"{len(readings):,} leituras, {N_MACHINES} máquinas ({N_ANOMALOUS} com anomalia) -> {DB_PATH}")


if __name__ == "__main__":
    main()
