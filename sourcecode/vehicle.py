from dataclasses import dataclass
from typing import Dict
import pandas as pd


@dataclass
class Vehicle:
    vid: int
    capacity: int


def generate_vehicles(
    n_vehicles: int,
    capacity: int
) -> Dict[int, Vehicle]:
    """
    Generate a homogeneous vehicle fleet.

    Parameters
    ----------
    n_vehicles : int
        Number of vehicles.
    capacity : int
        Load capacity for each vehicle.

    Returns
    -------
    Dict[int, Vehicle]
        Dictionary of vehicles indexed by vehicle id.
    """
    vehicles = {}

    for vid in range(1, n_vehicles + 1):
        vehicles[vid] = Vehicle(
            vid=vid,
            capacity=capacity
        )

    return vehicles

def init_vehicle_status(init_date, vehicle_csv):
    vehicles_df = pd.read_csv(vehicle_csv)
    
    records = []
    for ve in vehicles_df.values:
        records.append({
            "assigned_date":init_date,
            "vehicle_id": ve[0],
            "capacity": ve[1],
            "status": "idle",
            "current_route_id": None
        })
    return pd.DataFrame(records)