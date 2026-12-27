# Data center voltage dips

**Taiyeba S. Rabab | Power electronics and workload scheduling | Simulation study**

[Read the five-page report](Voltage_Droop_Study.pdf) · [Switching sweep](data/phase_audit.csv) · [Reproduce the failing case](circuits/timing_boundary.cir)

Four synthetic jobs share a regulated 5 V rail. The aim is to keep the rail at or above 4.65 V and finish within 1.15 ms. The design variables are the rated capacitance and the job launch times.

## Engineering decision

At 170 µs spacing the smallest nominal passing bank on the tested grid fell from 4,400 to 500 µF (88.6%). That comparison uses the averaged converter. The 500 µF result is not a hardware recommendation.

For a prototype I would start with **900 µF and 180 µs spacing**. At the same latest finish as 800 µF, it leaves about 29 mV more margin under the modeled stress. The study does not set an upper voltage limit. Check overshoot, component ratings and hardware response before any deployment.

| Bank | Launch gap | Lowest rail at 31.25 ns | Latest finish | Cases passing |
|---|---:|---:|---:|---:|
| 800 µF | 180 µs | 4.65119 V | 1.100 ms | 625/625 |
| 900 µF | 180 µs | 4.68010 V | 1.100 ms | 625/625 |
| 1,000 µF | 180 µs | 4.69758 V | 1.100 ms | 625/625 |
| 800 µF | 190 µs | 4.64955 V | 1.130 ms | 624/625 |

Each row crosses five carrier offsets with 125 jitter combinations under 20% capacitance loss and 35% higher ESR. The 2,500 cases are deterministic samples. The 180 µs grid includes the original nine switched cases. See [refined minima](data/refinement.csv) for numerical sensitivity.

**Counterexample.** With a 4 µs carrier advance, launches at 0, 200, 370 and 575 µs fail at 800 µF. The last job finishes on time at 1.125 ms. Python gives 4.649715 V and 4.649651 V at successively finer time steps. ngspice gives 4.648437 V. The models agree on the failure, but the difference exceeds the Python shortfall. Do not interpret the final digits as physical precision.

## Reproduction

Use Python 3.10+ in a virtual environment. The first two commands check the included results and rebuild the report after installation.

```sh
python3 -m pip install -r requirements.txt
python3 verify_results.py
python3 create_report.py
```

To rerun the full numerical study, choose one command below. Both overwrite generated results. Without ngspice the report uses the included SPICE measurements. Rerun ngspice after modifying a circuit or model.

```sh
python3 run_study.py
python3 run_study.py --ngspice ngspice
```

The report describes a fixed experiment. Update its narrative and regression checks if changing the assumptions. Matplotlib is optional for the separate SVG plotting script. Install it with `python3 -m pip install matplotlib` before running `python3 plot_results.py`.

## Original reference cases


| Case | Rated bank | Job starts (µs) | Minimum rail | Last finish |
|---|---:|---|---:|---:|
| Simultaneous at the staggered bank size, averaged | 500 µF | 0, 0, 0, 0 | 4.0776 V | 0.550 ms |
| Smallest simultaneous bank on the grid, averaged | 4,400 µF | 0, 0, 0, 0 | 4.6504 V | 0.550 ms |
| Smallest staggered bank on the grid, averaged | 500 µF | 0, 170, 340, 510 | 4.6637 V | 1.060 ms |
| Guarded case, nominal PWM | 800 µF | 0, 180, 360, 540 | 4.7441 V | 1.090 ms |
| Guarded case, lowest-voltage PWM corner | 800 µF | 0, 190, 350, 530 | 4.6523 V | 1.080 ms |

Worst completion across the nine derated PWM timing checks was 1.100 ms. The nominal averaged comparison saves 88.6% rated capacitance at the cost of 510 µs of additional completion time. The guarded 800 µF bank is the first rated bank on the tested grid to clear a 10 mV reserve in the averaged corner search and then clear the limit at all tested PWM corners. Its worst PWM margin is small, about 2.3 mV. The simultaneous 500 µF case also overshoots to 6.51 V after load release. The acceptance tests specify the minimum rail voltage and completion time. This result applies to the modeled cases and operating assumptions.

At 16 mΩ of round-trip cable resistance, the 48 V feed saves about 93% of cable energy compared with 12 V. The converter loss estimates are higher at 48 V for the chosen switch resistance and transition-time assumptions. Both feed cases use the same 5 V target and load schedule. Modeled total loss crosses over near 57.7 mΩ of round-trip cable resistance.

## Model and timing

- Four synthetic trapezoidal current pulses add 8 A each during their 530 µs flat portions. Rise and fall each take 10 µs. Added charge is 4.32 mC per job and 17.28 mC overall. Work is represented by fixed current demand and pulse duration. Delivered electrical energy can vary with voltage.
- The converter regulates 5 V using filtered output voltage and inductor current, a voltage PI controller and a proportional current loop. The load has 4 A of idle current. Source voltage is 12 V or 48 V, input capacitance is 1,200 µF, and the buck uses a 3 µH inductor with 3 mΩ DCR. Combined output-bank ESR starts at 2 mΩ + (5 Ω·µF / rated capacitance). The stress case uses 80% of rated capacitance and 135% of nominal ESR.
- The average model uses duty-weighted switch voltage and input current. The PWM model resolves both intervals of the 200 kHz carrier with an effective switch resistance. Assumed 4 and 10 mΩ switch-path resistances represent the 12 V and 48 V cases. The source supplies a first-order edge-loss term based on the assumed 25 ns combined transition time. These are study assumptions rather than part-level estimates.
- Voltage measurements start at work release, 0.750 ms into each transient. The Python model integrates loss and delivered energy from release through the end of the transient using the same time window for both distribution cases. Converter loss in the report includes inductor DCR, effective switch conduction and the edge-loss proxy. Output-bank ESR and cable losses are listed separately. The transient has a finite recovery period. Boundary changes in stored energy are accounted for separately in the balance check.
- The scheduler searches 100 µF capacitor increments. Uniform spacing is swept in 10 µs increments through 200 µs. Nonuniform spacings are searched on a 20 µs grid. Jitter is applied to the last three starts. The selected guarded case also has a 125-case averaged sensitivity audit on a 5 µs jitter lattice and nine switched timing checks including nominal timing. The grid limits the meaning of “smallest.”
- The switching model captures PWM ripple. It abstracts switching parasitics, deadtime, switch capacitances, device thermal behavior and loads outside the four synthetic pulses. All figures and tables are simulated.


## Scope of the search

The uniform grid uses 0–200 µs gaps in 10 µs steps. The additional grid uses three ordered absolute offsets from 20–200 µs at 20 µs intervals. Three schedules overlap per bank, giving 9,108 unique bank/schedule pairs across 66 banks. Unequal schedules extending beyond 200 µs were not exhaustively searched. The guarded search stops at the first passing bank. Its 10 mV reserve applies only to the averaged screening stage.

## Files

- `simulate.py` and `extensions.py` reproduce the baseline and cable-loss sweep.
- `phase_audit.py`, `compare_spacing.py`, `refine.py` and `boundary.py` generate the timing tests. Phase is an advance of the sawtooth carrier at release. All tested offsets align to integration steps.
- `build_circuits.py` generates the eight original decks. `boundary.py` adds the ninth. `check_spice.py` measures the decks in batch mode. The included results were checked with ngspice 45.2. LTspice compatibility was not tested.
- `production_12V` and `production_48V` are historical filenames for nominal simulations. They do not imply production qualification.
- `data/` holds numerical results. In summary.json, the six energy entries are cable, conduction, switching proxy, capacitor ESR, load and source, in mJ.
