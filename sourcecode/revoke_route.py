import pandas as pd

def revoke_routes(fail_date):
    # planning_date = config['planning_date']
    # route_stops_df = pd.read_csv(f"delivery_status_{planning_date.strftime("%Y-%m-%d").replace('-','_')}.csv")
    route_stops_df = pd.read_csv(f"delivery_status_{fail_date.strftime("%Y-%m-%d").replace('-','_')}.csv")
    route_request_list = []
    for req_date in route_stops_df['route_request_date'].unique():
        route_request = pd.read_csv(f"route_requests_{req_date.replace('-','_')}.csv")
        route_request_list.append(route_request)
    delivery_requests_df = pd.concat(route_request_list, ignore_index=True)
    delivery_requests_df["request_date"] = pd.to_datetime(
        delivery_requests_df["requested_datetime"]
    ).dt.date

    # create fail stops
    failed_stops = route_stops_df[
        route_stops_df["delivery_status"] == "failed"
        # route_stops_df["delivery_status"] != "delivered"
    ].drop(columns=['assign']).copy()
    # Step 2: ensure same type in failed_stops
    failed_stops["route_request_date"] = pd.to_datetime(
        failed_stops["route_request_date"]
    ).dt.date
    failed_stops = failed_stops.drop_duplicates()

    # Step 3: merge
    failed_stops = failed_stops.merge(
        delivery_requests_df[["customer_id", "no_of_demand", "preferred_time_window", "requested_datetime", "min_delivery_date", "max_delivery_date", "request_date"]],
        left_on=["customer_id", "route_request_date"],
        right_on=["customer_id", "request_date"],
        how="left"
    )

    # Step 4: (optional) drop helper column
    failed_stops = failed_stops.drop(columns=["request_date"])

    revoke_request = failed_stops[['customer_id','no_of_demand','preferred_time_window','requested_datetime','min_delivery_date','max_delivery_date']].copy()
    return revoke_request