## Generate delivery request

# **It generates:**
# - customer_id
# - no_of_demand
# - preferred_time_window
# - preferred_delivery_day_window
# - requested_datetime

# **It uses:**
# - a given number of requesting customers
# - a given total demand
# - a maximum demand per customer

# **Assumption**

# Your customer.csv comes from generate_customer_profiles() and has at least these columns:
# - cid
# - x
# - y
# - preferred_slot


import pandas as pd
import random
from datetime import datetime, timedelta
from typing import Optional


TIME_SLOTS = {
    1: "06:00-12:00",
    2: "12:00-18:00",
    3: "18:00-20:00"
}


def generate_delivery_requests(
    customer_csv: str,
    n_customers_requesting: int,
    total_demand: int,
    max_demand_per_customer: int,
    request_date: str,
    min_day_window: int,
    max_day_window: int,
    seed: Optional[int] = 42
) -> pd.DataFrame:
    """
    Generate delivery requests from customer profiles.

    Parameters
    ----------
    customer_csv : str
        Path to customer.csv
    n_customers_requesting : int
        Number of customers who request delivery
    total_demand : int
        Total demand across selected customers
    max_demand_per_customer : int
        Maximum demand for each customer
    request_date : str
        Request date in 'YYYY-MM-DD' format
    min_day_window : int
        Minimum delivery day window from requested date
    max_day_window : int
        Maximum delivery day window from requested date
    seed : int, optional
        Random seed

    Returns
    -------
    pd.DataFrame
        Columns:
        - customer_id
        - no_of_demand
        - preferred_time_window
        - requested_datetime
        - min_delivery_date
        - max_delivery_date
    """
    if seed is not None:
        random.seed(seed)

    customers = pd.read_csv(customer_csv)

    # -----------------------------
    # Basic validation
    # -----------------------------
    if "cid" not in customers.columns:
        raise ValueError("customer.csv must contain column 'cid'.")

    if "preferred_slot" not in customers.columns:
        raise ValueError("customer.csv must contain column 'preferred_slot'.")

    if min_day_window < 0 or max_day_window < 0:
        raise ValueError("min_day_window and max_day_window must be non-negative.")

    if min_day_window > max_day_window:
        raise ValueError("min_day_window must be less than or equal to max_day_window.")

    available_customers = len(customers)

    if n_customers_requesting > available_customers:
        raise ValueError(
            f"Requested {n_customers_requesting} customers, but only {available_customers} are available."
        )

    if total_demand < n_customers_requesting:
        raise ValueError(
            "total_demand must be at least equal to n_customers_requesting."
        )

    if total_demand > n_customers_requesting * max_demand_per_customer:
        raise ValueError(
            "total_demand is too large for the given number of customers and max_demand_per_customer."
        )

    # -----------------------------
    # Select requesting customers
    # -----------------------------
    selected = customers.sample(n=n_customers_requesting, random_state=seed).copy()
    selected = selected.reset_index(drop=True)

    # -----------------------------
    # Allocate demand
    # Each selected customer gets at least 1
    # -----------------------------
    demands = [1] * n_customers_requesting
    remaining = total_demand - n_customers_requesting

    while remaining > 0:
        idx = random.randint(0, n_customers_requesting - 1)
        if demands[idx] < max_demand_per_customer:
            demands[idx] += 1
            remaining -= 1

    selected["no_of_demand"] = demands

    # -----------------------------
    # Map preferred slot to time window
    # -----------------------------
    selected["preferred_time_window"] = selected["preferred_slot"].map(TIME_SLOTS)

    # -----------------------------
    # Generate requested datetime
    # and delivery date window
    # -----------------------------
    base_date = datetime.strptime(request_date, "%Y-%m-%d")

    requested_datetimes = []
    min_delivery_dates = []
    max_delivery_dates = []

    for _ in range(n_customers_requesting):
        random_seconds = random.randint(0, 23 * 3600 + 59 * 60 + 59)
        req_dt = base_date + timedelta(seconds=random_seconds)
        requested_datetimes.append(req_dt)

        min_delivery_date = req_dt.date() + timedelta(days=min_day_window)
        max_delivery_date = req_dt.date() + timedelta(days=max_day_window)

        min_delivery_dates.append(min_delivery_date)
        max_delivery_dates.append(max_delivery_date)

    selected["requested_datetime"] = requested_datetimes
    selected["min_delivery_date"] = min_delivery_dates
    selected["max_delivery_date"] = max_delivery_dates

    # -----------------------------
    # Final output
    # -----------------------------
    result = selected.rename(columns={"cid": "customer_id"})[
        [
            "customer_id",
            "no_of_demand",
            "preferred_time_window",
            "requested_datetime",
            "min_delivery_date",
            "max_delivery_date"
        ]
    ].sort_values("customer_id").reset_index(drop=True)

    return result


def get_route_file_name(rundate):
    return f"route_requests_{rundate.strftime("%Y-%m-%d").replace('-','_')}.csv"