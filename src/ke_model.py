"""Build PyPSA networks of the K-Electric (Karachi) power system from the CSVs in data/."""

import pathlib

import numpy as np
import pandas as pd
import pypsa

DATA = pathlib.Path(__file__).resolve().parents[1] / "data"


def load_inputs(data=DATA):
    return {
        "generators": pd.read_csv(data / "generators.csv").set_index("name"),
        "storage": pd.read_csv(data / "storage_units.csv").set_index("name"),
        "carriers": pd.read_csv(data / "carriers.csv"),
        "profiles": pd.read_csv(data / "renewable_profiles_2025.csv", parse_dates=["snapshot"]).set_index("snapshot"),
        "demand": pd.read_csv(data / "demand_2025_synthetic.csv", parse_dates=["snapshot"]).set_index("snapshot")["Load"],
        "growth": pd.read_csv(data / "demand_growth.csv").set_index("year")["demand_index"],
    }


def build_network(inputs, years, allow_new=True, discount_rate=0.08):
    """Single-bus KE network.

    years: one year gives a dispatch model; several give a multi-period
    capacity expansion model with one investment period per year.
    allow_new: include the candidate solar, wind and battery projects.
    """
    gens, storage, profiles = inputs["generators"], inputs["storage"], inputs["profiles"]
    multi = len(years) > 1
    n = pypsa.Network()

    if multi:
        n.set_snapshots(pd.MultiIndex.from_product([years, profiles.index], names=["period", "timestep"]))
        n.investment_periods = years
        n.investment_period_weightings["objective"] = [(1 + discount_rate) ** -(y - years[0]) for y in years]
        n.investment_period_weightings["years"] = 1
    else:
        n.set_snapshots(profiles.index)

    def repeat(values):
        return pd.Series(np.tile(values, len(years)), index=n.snapshots)

    n.add("Bus", "KE")
    for _, c in inputs["carriers"].iterrows():
        if c["name"] != "AC":
            n.add("Carrier", c["name"], color=c["color"])

    load = np.concatenate([inputs["demand"].values * inputs["growth"][y] for y in years])
    n.add("Load", "Karachi demand", bus="KE", p_set=pd.Series(load, index=n.snapshots))

    for name, g in gens.iterrows():
        if g.p_nom_extendable and not allow_new:
            continue
        attrs = dict(
            bus="KE", carrier=g.carrier, p_nom=g.p_nom, marginal_cost=g.marginal_cost,
            p_min_pu=0 if pd.isna(g.p_min_pu) else g.p_min_pu,
            p_nom_extendable=bool(g.p_nom_extendable), p_nom_max=g.p_nom_max,
            capital_cost=g.capital_cost, build_year=int(g.build_year), lifetime=g.lifetime,
        )
        if name in profiles.columns:              # variable renewables
            attrs["p_max_pu"] = repeat(profiles[name].values)
        else:                                     # thermal plants and NTDC import
            attrs["p_max_pu"] = g.p_max_pu
            if not pd.isna(g.ramp_limit_up):
                attrs["ramp_limit_up"] = g.ramp_limit_up
                attrs["ramp_limit_down"] = g.ramp_limit_down
        n.add("Generator", name, **attrs)

    if allow_new:
        for name, s in storage.iterrows():
            n.add(
                "StorageUnit", name, bus="KE", carrier="Battery", p_nom_extendable=True,
                p_nom_max=s.p_nom_max, max_hours=s.max_hours, efficiency_store=s.efficiency_store,
                efficiency_dispatch=s.efficiency_dispatch, capital_cost=s.capital_cost,
                build_year=int(s.build_year), lifetime=s.lifetime, cyclic_state_of_charge=True,
            )
    return n
