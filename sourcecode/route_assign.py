import pandas as pd

def build_routes_and_stops(
    route_solutions,
    vehicles_df,
    route_request_date,
    planned_date
):
    """
    Build routes_df and route_stops_df from optimized routes,
    and assign one route to one idle vehicle where possible.

    Parameters
    ----------
    route_solutions : list[list[int]]
        Optimized routes. Each route is a list of customer_ids.
    vehicles_df : pd.DataFrame
        Must contain:
        - vehicle_id
        - capacity
        - status
        - current_route_id
    planned_date : str
        Delivery planning date in 'YYYY-MM-DD' format

    Returns
    -------
    routes_df : pd.DataFrame
    route_stops_df : pd.DataFrame
    updated_vehicles_df : pd.DataFrame
    """
    vehicles_df = vehicles_df.copy()

    idle_vehicles = (
        vehicles_df[vehicles_df["status"] == "idle"]
        .sort_values("vehicle_id")
        .reset_index(drop=True)
    )

    route_records = []
    stop_records = []

    for i, route in enumerate(route_solutions, start=1):
        route_id = i
        vehicle_id = None
        route_status = "pending"

        # Assign one idle vehicle to one route
        if i <= len(idle_vehicles):
            vehicle_id = int(idle_vehicles.loc[i - 1, "vehicle_id"])
            route_status = "assigned"

        route_records.append({
            "planned_date": planned_date,
            "route_id": route_id,
            "route_request_date": route_request_date,
            "vehicle_id": vehicle_id,
            "route_status": route_status,
            "total_stops": len(route)
        })

        for seq, customer_id in enumerate(route, start=1):
            stop_records.append({
                "planned_date": planned_date,
                "route_id": route_id,
                "route_request_date": route_request_date,
                "vehicle_id": vehicle_id,
                "stop_sequence": seq,
                "customer_id": customer_id,
                "delivery_status": "pending",
                "attempt_count": 0,
                "actual_delivery_time": None,
                "fail_reason": None
            })

    routes_df = pd.DataFrame(route_records)
    route_stops_df = pd.DataFrame(stop_records)

    # Update assigned vehicles
    assigned_routes = routes_df.dropna(subset=["vehicle_id"])

    for _, row in assigned_routes.iterrows():
        vid = int(row["vehicle_id"])
        rid = int(row["route_id"])

        vehicles_df.loc[vehicles_df["vehicle_id"] == vid, "status"] = "assigned"
        vehicles_df.loc[vehicles_df["vehicle_id"] == vid, "current_route_id"] = rid

    return routes_df, route_stops_df, vehicles_df


# 4. Update delivery status for one stop

def update_stop_status(
    route_stops_df,
    route_id,
    stop_sequence,
    delivery_status,
    actual_delivery_time=None,
    fail_reason=None
):
    """
    Update delivery result for one stop.

    Parameters
    ----------
    route_stops_df : pd.DataFrame
    route_id : int
    stop_sequence : int
    delivery_status : str
        'delivered', 'failed', or 'pending'
    actual_delivery_time : optional
    fail_reason : optional

    Returns
    -------
    pd.DataFrame
        Updated route_stops_df
    """
    route_stops_df = route_stops_df.copy()

    mask = (
        (route_stops_df["route_id"] == route_id) &
        (route_stops_df["stop_sequence"] == stop_sequence)
    )

    if mask.sum() == 0:
        raise ValueError("No matching stop found for the given route_id and stop_sequence.")

    route_stops_df.loc[mask, "delivery_status"] = delivery_status
    route_stops_df.loc[mask, "actual_delivery_time"] = actual_delivery_time
    route_stops_df.loc[mask, "fail_reason"] = fail_reason

    if delivery_status in ["delivered", "failed"]:
        route_stops_df.loc[mask, "attempt_count"] = route_stops_df.loc[mask, "attempt_count"] + 1

    return route_stops_df


# 5. Refresh route status from stop statuses

def refresh_route_status(routes_df, route_stops_df):
    """
    Refresh each route status based on its stop statuses.

    Rules
    -----
    - all pending      -> assigned or pending stays unchanged unless no vehicle
    - all delivered    -> completed
    - some delivered /
      some pending     -> in_progress
    - delivered+failed only, no pending -> partial
    - all failed       -> failed
    """
    routes_df = routes_df.copy()

    for route_id in routes_df["route_id"].unique():
        stops = route_stops_df[route_stops_df["route_id"] == route_id]
        statuses = set(stops["delivery_status"])

        current_vehicle_id = routes_df.loc[routes_df["route_id"] == route_id, "vehicle_id"].iloc[0]

        if statuses == {"delivered"}:
            new_status = "completed"
        elif statuses == {"failed"}:
            new_status = "failed"
        elif "pending" in statuses and ("delivered" in statuses or "failed" in statuses):
            new_status = "in_progress"
        elif statuses.issubset({"delivered", "failed"}) and "pending" not in statuses:
            new_status = "partial"
        else:
            new_status = "assigned" if pd.notna(current_vehicle_id) else "pending"

        routes_df.loc[routes_df["route_id"] == route_id, "route_status"] = new_status

    return routes_df


# 6. Refresh vehicle status from routes

def refresh_vehicle_status(vehicles_df, routes_df):
    """
    Update vehicle status from assigned route status.
    """
    vehicles_df = vehicles_df.copy()

    # Reset first
    vehicles_df["status"] = "idle"
    vehicles_df["current_route_id"] = None

    active_route_statuses = {"assigned", "in_progress"}

    active_routes = routes_df[
        routes_df["vehicle_id"].notna() &
        routes_df["route_status"].isin(active_route_statuses)
    ]

    for _, row in active_routes.iterrows():
        vid = int(row["vehicle_id"])
        rid = int(row["route_id"])

        if row["route_status"] == "assigned":
            vstatus = "assigned"
        else:
            vstatus = "delivering"

        vehicles_df.loc[vehicles_df["vehicle_id"] == vid, "status"] = vstatus
        vehicles_df.loc[vehicles_df["vehicle_id"] == vid, "current_route_id"] = rid

    return vehicles_df


import pandas as pd


def reassign_pending_routes(
    routes_df,
    route_stops_df,
    vehicles_df,
    planned_date,
    run_time=None
):
    """
    Reassign pending routes to idle vehicles for the given planned date.

    Parameters
    ----------
    routes_df : pd.DataFrame
        Must contain:
        - route_id
        - planned_date
        - vehicle_id
        - route_status

    route_stops_df : pd.DataFrame
        Must contain:
        - route_id
        - planned_date
        - vehicle_id
        - stop_sequence
        - customer_id
        - delivery_status

    vehicles_df : pd.DataFrame
        Must contain:
        - vehicle_id
        - status
        - current_route_id

    planned_date : str
        Date to process, e.g. '2026-03-30'

    run_time : str, optional
        Reassignment run time for logging, e.g. '10:00'

    Returns
    -------
    routes_df : pd.DataFrame
        Updated routes table
    route_stops_df : pd.DataFrame
        Updated route stops table
    vehicles_df : pd.DataFrame
        Updated vehicles table
    reassignment_log_df : pd.DataFrame
        Log of reassignment actions
    """
    routes_df = routes_df.copy()
    route_stops_df = route_stops_df.copy()
    vehicles_df = vehicles_df.copy()

    # -------------------------------------------------
    # 1. Get idle vehicles
    # -------------------------------------------------
    idle_vehicles = (
        vehicles_df[vehicles_df["status"] == "idle"]
        .sort_values("vehicle_id")
        .reset_index(drop=True)
    )

    # -------------------------------------------------
    # 2. Get pending routes for the planned date
    # -------------------------------------------------
    pending_routes = (
        routes_df[
            (routes_df["planned_date"] == planned_date) &
            (routes_df["route_status"] == "pending")
        ]
        .sort_values("route_id")
        .reset_index(drop=True)
    )

    # -------------------------------------------------
    # 3. Assign one pending route to one idle vehicle
    # -------------------------------------------------
    n_assign = min(len(idle_vehicles), len(pending_routes))

    reassignment_logs = []

    for i in range(n_assign):
        vehicle_id = int(idle_vehicles.loc[i, "vehicle_id"])
        route_id = int(pending_routes.loc[i, "route_id"])

        # Update routes_df
        routes_df.loc[routes_df["route_id"] == route_id, "vehicle_id"] = vehicle_id
        routes_df.loc[routes_df["route_id"] == route_id, "route_status"] = "assigned"

        # Update route_stops_df
        route_stops_df.loc[route_stops_df["route_id"] == route_id, "vehicle_id"] = vehicle_id

        # Update vehicles_df
        vehicles_df.loc[vehicles_df["vehicle_id"] == vehicle_id, "status"] = "assigned"
        vehicles_df.loc[vehicles_df["vehicle_id"] == vehicle_id, "current_route_id"] = route_id

        # Log
        reassignment_logs.append({
            "planned_date": planned_date,
            "run_time": run_time,
            "route_id": route_id,
            "vehicle_id": vehicle_id,
            "action": "pending_route_reassigned"
        })

    reassignment_log_df = pd.DataFrame(reassignment_logs)

    return routes_df, route_stops_df, vehicles_df, reassignment_log_df