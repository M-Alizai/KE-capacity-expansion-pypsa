# Karachi Power System: Dispatch and Capacity Expansion with PyPSA

A [PyPSA](https://pypsa.org/) model of the **K-Electric (KE)** system serving Karachi, used to answer:
**what are K-Electric's auctioned solar, wind and hybrid projects worth to the system between 2025 and 2035?**

Built with **Python · PyPSA · HiGHS · pandas**.

> **Status: work in progress.** This is a first version of the model. Plant data, costs and demand
> will be enriched and validated against published sources in later stages, so results should be
> read as indicative.

![Generation mix 2025-2035](results/figures/generation_mix_2025_2035.png)

## What the model does

| Run | Description |
|---|---|
| **Dispatch 2025** | Least-cost hourly operation of the existing fleet (gas, RLNG, imported coal, solar) plus imports from the national grid (NTDC), for 8,760 hours |
| **Capacity expansion 2025–2035** | Multi-period optimisation with 11 annual investment periods and an 8% discount rate. The optimiser decides whether and when to build 660 MW of auctioned solar, wind and hybrid projects and up to 370 MW of 4-hour batteries |
| **Counterfactual** | The same 2025–2035 period with no new projects, to measure their value |

The expansion model has about 1.3 million variables and solves to optimality with the
open-source HiGHS solver in a few minutes.

## Key results (illustrative demand)

| Metric | With new projects | Without |
|---|---|---|
| Present value of system cost, 2025–2035 | **15.86 billion** | 16.07 billion |
| Saving from the new projects | **215 million (1.3%)** | |
| Solar and wind share of generation, 2035 | 5.6% | 0.7% |
| Imports from the national grid, 2035 | 8,765 GWh | 9,918 GWh |

**Findings**
- The optimiser builds **every auctioned renewable project at full size** as soon as it becomes
  available: at the assumed costs, they pay for themselves through fuel and import savings.
- New solar and wind mostly **displace imports from the national grid**, not RLNG. RLNG output
  barely changes because the plants' minimum-load limits keep them running. Flexibility, not
  renewable capacity, becomes the next constraint.
- **Batteries are not built** at the assumed capital cost: with renewables only around 6% of
  generation, there is little surplus energy to shift.
- Annual system cost grows with demand in both cases, but the gap widens each year as more
  projects come online.

![Annual system cost and renewable share](results/figures/cost_and_renewable_share.png)

![Dispatch around the 2025 peak](results/figures/dispatch_peak_week_2025.png)

## Data

| Input | Source |
|---|---|
| Existing plants: capacity, fuel, build year | K-Electric fleet as listed in public sources (NEPRA, IGCEP 2025–35) |
| Plant costs and technical limits | `data/generators.csv` (marginal cost, minimum load, ramp limits) |
| Candidate projects | K-Electric's 640 MW renewables auction (Bela, Winder, Deh Metha Ghar, Deh Halkani, Dhabeji hybrid) |
| Solar and wind hourly profiles | `data/renewable_profiles_2025.csv` |
| Demand growth 2025–2035 | IGCEP demand forecast, about 0.9% a year |
| Hourly demand 2025 | **Synthetic**: built from NASA POWER temperature and humidity for Karachi, scaled to an illustrative 3,800 MW peak (`scripts/build_demand.py`) |

> Costs are in the monetary units of the input data (per MWh for operation, per MW per year for
> investment). Results illustrate the method and do not represent K-Electric's actual costs or demand.

## Repository structure

```
├── data/
│   ├── generators.csv               # existing plants and candidate projects
│   ├── storage_units.csv            # candidate batteries
│   ├── carriers.csv
│   ├── renewable_profiles_2025.csv  # hourly solar and wind capacity factors
│   ├── demand_2025_synthetic.csv    # synthetic hourly demand
│   ├── demand_growth.csv            # demand index 2025-2035
│   └── weather/karachi_2025.csv     # NASA POWER weather
├── notebooks/
│   └── ke_capacity_expansion.ipynb  # all three model runs, results and figures
├── results/                         # CSV results and figures
├── scripts/
│   └── build_demand.py              # builds the synthetic demand profile
└── src/
    └── ke_model.py                  # builds the PyPSA network from data/
```

## How to run

```bash
pip install -r requirements.txt
jupyter notebook notebooks/ke_capacity_expansion.ipynb
```

## Limitations and next steps

- Single node: no transmission constraints within Karachi
- Candidate projects are capped at their auctioned size; next, let solar, wind and storage expand
  freely to find the cost-optimal mix
- Sensitivities on fuel prices, import price and capital costs
- Unit commitment for RLNG plants, and coupling with a national NTDC model

## Author

**Manzoor Ahmed Alizai**, energy systems engineer working on optimisation and AI for the energy transition.
[LinkedIn](https://www.linkedin.com/in/malizai)
