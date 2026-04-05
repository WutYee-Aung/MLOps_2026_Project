import pandas as pd
import math
from dataclasses import dataclass
from typing import Dict, List, Tuple


TIME_WINDOW_MAP = {
    "06:00-12:00": (6 * 60, 12 * 60),
    "12:00-18:00": (12 * 60, 18 * 60),
    "18:00-20:00": (18 * 60, 20 * 60),
}


@dataclass
class ActiveCustomer:
    cid: int
    x: float
    y: float
    demand: int
    ready_time: int
    due_time: int
    service_time: int


def euclidean_distance(x1, y1, x2, y2):
    return math.hypot(x1 - x2, y1 - y2)


def build_distance_matrix(depot: Tuple[float, float], active_customers: Dict[int, ActiveCustomer]):
    """
    Build distance matrix with depot as index 0 and customers as 1..n by sorted customer id.
    """
    ordered_ids = sorted(active_customers.keys())
    nodes = [(0, depot[0], depot[1])] + [
        (cid, active_customers[cid].x, active_customers[cid].y) for cid in ordered_ids
    ]

    n = len(nodes)
    D = [[0.0] * n for _ in range(n)]

    for i in range(n):
        for j in range(n):
            _, x1, y1 = nodes[i]
            _, x2, y2 = nodes[j]
            D[i][j] = euclidean_distance(x1, y1, x2, y2)

    return D, ordered_ids


def build_vrptw_instance(
    customer_csv: str,
    # delivery_request_csv: str,
    delivery_request_df: pd.DataFrame,
    planning_date: str,
    depot_x: float,
    depot_y: float,
    n_vehicles: int,
    vehicle_capacity: int,
    service_time: int = 10
):
    """
    Build one VRPTW instance for a selected planning date.
    """
    customers = pd.read_csv(customer_csv)
    # requests = pd.read_csv(delivery_request_csv)
    requests = delivery_request_df

    # Date conversion
    requests["min_delivery_date"] = pd.to_datetime(requests["min_delivery_date"]).dt.date
    requests["max_delivery_date"] = pd.to_datetime(requests["max_delivery_date"]).dt.date
    planning_date_obj = pd.to_datetime(planning_date).date()

    # Keep only requests valid for the planning date
    active_requests = requests[
        (requests["min_delivery_date"] <= planning_date_obj) &
        (requests["max_delivery_date"] >= planning_date_obj)
    ].copy()

    # Merge with customer coordinates
    merged = active_requests.merge(
        customers,
        left_on="customer_id",
        right_on="cid",
        how="left"
    )

    if merged["x"].isna().any() or merged["y"].isna().any():
        raise ValueError("Some customer_id values in delivery requests do not exist in customer.csv")

    # Build optimizer-ready customers
    active_customers = {}

    for _, row in merged.iterrows():
        tw = TIME_WINDOW_MAP[row["preferred_time_window"]]
        cid = int(row["customer_id"])

        if cid in active_customers:
            active_customers[cid].demand += row["no_of_demand"]
        else:
            active_customers[cid] = ActiveCustomer(
                cid=cid,
                x=float(row["x"]),
                y=float(row["y"]),
                demand=int(row["no_of_demand"]),
                ready_time=tw[0],
                due_time=tw[1],
                service_time=service_time
            )

    # Build distance matrix
    depot = (depot_x, depot_y)
    distance_matrix, ordered_customer_ids = build_distance_matrix(depot, active_customers)

    return {
        "planning_date": planning_date,
        "depot": {"x": depot_x, "y": depot_y},
        "active_customers": active_customers,
        "ordered_customer_ids": ordered_customer_ids,
        "distance_matrix": distance_matrix,
        "n_vehicles": n_vehicles,
        "vehicle_capacity": vehicle_capacity,
    }