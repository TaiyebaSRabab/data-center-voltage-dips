"""Generate simulated study figures from the reproducible CSV results."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent
FIGURES = ROOT / "figures"
RELEASE_MS = 0.750
LIMIT_V = 4.65

plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False})


def read(name):
    return np.genfromtxt(ROOT / "data" / f"{name}.csv", delimiter=",", names=True)


def save(fig, name):
    fig.tight_layout()
    fig.savefig(FIGURES / f"{name}.svg", bbox_inches="tight")
    plt.close(fig)


def main():
    FIGURES.mkdir(exist_ok=True)
    sweep = read("uniform_sweep")
    fig, ax = plt.subplots(figsize=(8, 4.5))
    for cap in (500, 800, 1600, 4400):
        rows = sweep[sweep["cap_uF"] == cap]
        ax.plot(rows["spacing_us"], 1000 * (5 - rows["min_V"]), label=f"{cap:,} µF")
    ax.axhline(1000 * (5 - LIMIT_V), color="#a74230", linestyle="--", label="350 mV limit")
    ax.set(xlabel="Delay between consecutive starts (µs)", ylabel="Dip below 5 V (mV)",
           title="Simulated voltage dip versus start spacing")
    ax.legend()
    save(fig, "dip_vs_delay")

    fig, (voltage, current) = plt.subplots(2, 1, sharex=True, figsize=(8, 5.5))
    for name, label, color in (
        ("simultaneous_small", "Same start", "#a74230"),
        ("staggered_small", "170 µs spacing", "#087a6c"),
    ):
        rows = read(name)
        t = 1000 * rows["time_s"] - RELEASE_MS
        voltage.plot(t, rows["rail_V"], label=label, color=color)
        current.plot(t, rows["load_A"], color=color)
    voltage.axhline(LIMIT_V, color="#50565e", linestyle="--")
    voltage.set(ylabel="Rail voltage (V)", title="Simulated load and voltage at 500 µF")
    current.set(xlabel="Time since release (ms)", ylabel="Load current (A)", xlim=(-0.06, 1.2))
    current.axvline(1.15, color="#50565e", linestyle="--", label="Deadline")
    voltage.legend()
    current.legend()
    save(fig, "paired_waveforms")

    rows = read("pwm_derated")
    t = 1000 * rows["time_s"] - RELEASE_MS
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.fill_between(t, rows["pwm_cycle_min_V"], rows["pwm_cycle_max_V"],
                    color="#8bcbbd", alpha=0.5, label="PWM cycle span")
    ax.plot(t, rows["averaged_model_V"], color="#192d48", label="Average model")
    ax.plot(t, rows["pwm_cycle_average_V"], color="#087a6c", linestyle="--", label="PWM cycle mean")
    ax.axhline(LIMIT_V, color="#a74230", linestyle=":", label="4.65 V limit")
    ax.set(xlabel="Time since release (ms)", ylabel="Rail voltage (V)", xlim=(0, 1.1),
           title="Simulated PWM ripple at the lowest-voltage corner")
    ax.legend()
    save(fig, "pwm_verification")

    rows = read("cable_crossover")
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.plot(rows["cable_mOhm"], rows["loss_12V_mJ"], label="12 V feed")
    ax.plot(rows["cable_mOhm"], rows["loss_48V_mJ"], label="48 V feed")
    ax.set(xlabel="Round-trip cable resistance (mΩ)", ylabel="Total loss energy (mJ)",
           title="Simulated losses feeding the same 5 V workload")
    ax.legend()
    save(fig, "cable_loss_crossover")


if __name__ == "__main__":
    main()
