import alns_supporting_functions as s_funs

# Step 4: Clarke–Wright initial solution
def clarke_wright_initial_solution(instance):
    """
    Generate an initial feasible solution using the Clarke–Wright Savings algorithm.

    Parameters
    ----------
    instance : dict
        Output from build_vrptw_instance()

    Returns
    -------
    list[list[int]]
        Initial solution as a list of routes.
        Each route is a list of customer_ids.
    """
    active_customers = instance["active_customers"]
    D = instance["distance_matrix"]
    n_vehicles = instance["n_vehicles"]

    cid_to_idx, idx_to_cid = s_funs.build_customer_index_maps(instance)
    customer_ids = list(instance["ordered_customer_ids"])

    # -------------------------------------------------
    # Step 1: start with one route per customer
    # -------------------------------------------------
    routes = [[cid] for cid in customer_ids]

    # route lookup: customer_id -> route object reference is tricky,
    # so we use route indices dynamically
    # -------------------------------------------------
    # Step 2: compute savings
    # S_ij = d(i,0) + d(0,j) - d(i,j)
    # -------------------------------------------------
    savings = []

    for i_pos in range(len(customer_ids)):
        for j_pos in range(i_pos + 1, len(customer_ids)):
            ci = customer_ids[i_pos]
            cj = customer_ids[j_pos]

            i = cid_to_idx[ci]
            j = cid_to_idx[cj]

            s_ij = D[i][0] + D[0][j] - D[i][j]
            savings.append((s_ij, ci, cj))

    # Sort descending by saving
    savings.sort(reverse=True, key=lambda x: x[0])

    # -------------------------------------------------
    # Step 3: merge routes greedily
    # -------------------------------------------------
    for saving, ci, cj in savings:
        route_i = None
        route_j = None

        for r in routes:
            if ci in r:
                route_i = r
            if cj in r:
                route_j = r

        # Skip if same route or missing
        if route_i is None or route_j is None or route_i is route_j:
            continue

        # Only merge end-to-end routes
        candidates = []

        # route_i end + route_j start
        if route_i[-1] == ci and route_j[0] == cj:
            candidates.append(route_i + route_j)

        # route_j end + route_i start
        if route_j[-1] == cj and route_i[0] == ci:
            candidates.append(route_j + route_i)

        # reverse route_i if ci at start, then join
        if route_i[0] == ci and route_j[0] == cj:
            candidates.append(list(reversed(route_i)) + route_j)

        # reverse route_j if cj at end, then join
        if route_i[-1] == ci and route_j[-1] == cj:
            candidates.append(route_i + list(reversed(route_j)))

        merged = None
        for candidate in candidates:
            if s_funs.check_feasibility(candidate, instance, cid_to_idx):
                merged = candidate
                break

        if merged is not None:
            routes.remove(route_i)
            routes.remove(route_j)
            routes.append(merged)

    # -------------------------------------------------
    # Step 4: if routes exceed fleet size, keep as is for now
    # ALNS can improve later
    # -------------------------------------------------
    if len(routes) > n_vehicles:
        print(
            f"Warning: Clarke-Wright produced {len(routes)} routes, "
            f"which exceeds available vehicles ({n_vehicles})."
        )

    return routes