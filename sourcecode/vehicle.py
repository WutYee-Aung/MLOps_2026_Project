from dataclasses import dataclass
from typing import Dict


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