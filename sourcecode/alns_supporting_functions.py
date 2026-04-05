import copy
import random

# Step 1: Supporting helpers for this instance format
def build_customer_index_maps(instance):
    """
    Create mappings between customer_id and distance-matrix index.

    Returns
    -------
    cid_to_idx : dict
        customer_id -> matrix index
    idx_to_cid : dict
        matrix index -> customer_id
    """
    ordered_ids = instance["ordered_customer_ids"]

    cid_to_idx = {}
    idx_to_cid = {}

    for i, cid in enumerate(ordered_ids, start=1):
        cid_to_idx[cid] = i
        idx_to_cid[i] = cid

    return cid_to_idx, idx_to_cid

# 2. check_feasibility(route, instance, cid_to_idx)
# This checks:
    # - total demand does not exceed vehicle capacity
    # - arrival time stays within each customer time window

def check_feasibility(route, instance, cid_to_idx):
    """
    Check whether a route is feasible under:
    - vehicle capacity
    - customer time windows

    Parameters
    ----------
    route : list[int]
        Sequence of customer_ids
    instance : dict
        VRPTW instance
    cid_to_idx : dict
        customer_id -> distance matrix index

    Returns
    -------
    bool
        True if feasible, otherwise False
    """
    active_customers = instance["active_customers"]
    D = instance["distance_matrix"]
    vehicle_capacity = instance["vehicle_capacity"]

    # -----------------------------
    # Capacity check
    # -----------------------------
    total_demand = sum(active_customers[cid].demand for cid in route)
    if total_demand > vehicle_capacity:
        return False

    # -----------------------------
    # Time window check
    # -----------------------------
    current_time = 0
    prev_idx = 0  # depot

    for cid in route:
        cust = active_customers[cid]
        curr_idx = cid_to_idx[cid]

        # Travel time
        current_time += D[prev_idx][curr_idx]

        # Wait if vehicle arrives early
        if current_time < cust.ready_time:
            current_time = cust.ready_time

        # Infeasible if arrives after due time
        if current_time > cust.due_time:
            return False

        # Service time
        current_time += cust.service_time
        prev_idx = curr_idx

    return True

# 3. compute_route_distance(route, instance, cid_to_idx)

# This computes:
    # - depot → first customer
    # - customer-to-customer travel
    # - last customer → depot

def compute_route_distance(route, instance, cid_to_idx):
    """
    Compute total distance of one route:
    depot -> customers in route order -> depot
    """
    D = instance["distance_matrix"]

    if not route:
        return 0.0

    total = D[0][cid_to_idx[route[0]]]

    for i in range(len(route) - 1):
        total += D[cid_to_idx[route[i]]][cid_to_idx[route[i + 1]]]

    total += D[cid_to_idx[route[-1]]][0]

    return total


# 3. destroy_solution(solution, n_remove, method="random")

# This removes some customers from the current solution.
# For now, add two simple destroy methods:
    # - random
    # - worst

def destroy_solution(solution, instance, cid_to_idx, n_remove, method="random"):
    """
    Remove a subset of customers from the current solution.

    Parameters
    ----------
    solution : list[list[int]]
        Current solution
    instance : dict
        VRPTW instance
    cid_to_idx : dict
        customer_id -> matrix index
    n_remove : int
        Number of customers to remove
    method : str
        'random' or 'worst'

    Returns
    -------
    partial_solution : list[list[int]]
        Solution after removing selected customers
    removed_customers : list[int]
        Removed customer ids
    """
    partial_solution = copy.deepcopy(solution)
    all_customers = [cid for route in partial_solution for cid in route]

    if n_remove <= 0:
        return partial_solution, []

    n_remove = min(n_remove, len(all_customers))

    # -----------------------------
    # Random removal
    # -----------------------------
    if method == "random":
        removed_customers = random.sample(all_customers, n_remove)

    # -----------------------------
    # Worst removal
    # Remove customers with highest marginal route cost
    # -----------------------------
    elif method == "worst":
        scored_customers = []

        for route in partial_solution:
            for idx, cid in enumerate(route):
                prev_node = 0 if idx == 0 else cid_to_idx[route[idx - 1]]
                curr_node = cid_to_idx[cid]
                next_node = 0 if idx == len(route) - 1 else cid_to_idx[route[idx + 1]]

                D = instance["distance_matrix"]

                marginal_cost = D[prev_node][curr_node] + D[curr_node][next_node] - D[prev_node][next_node]
                scored_customers.append((marginal_cost, cid))

        scored_customers.sort(reverse=True, key=lambda x: x[0])
        removed_customers = [cid for _, cid in scored_customers[:n_remove]]

    else:
        raise ValueError("method must be 'random' or 'worst'")

    # Remove selected customers from routes
    for cid in removed_customers:
        for route in partial_solution:
            if cid in route:
                route.remove(cid)
                break

    # Remove empty routes
    partial_solution = [route for route in partial_solution if route]

    return partial_solution, removed_customers


# 4. repair_solution(partial_solution, removed_customers)

# This reinserts removed customers into feasible positions with the lowest additional distance.

def repair_solution(partial_solution, removed_customers, instance, cid_to_idx):
    """
    Reinsert removed customers into feasible positions using minimum additional cost.

    Parameters
    ----------
    partial_solution : list[list[int]]
        Incomplete solution
    removed_customers : list[int]
        Customers to reinsert
    instance : dict
        VRPTW instance
    cid_to_idx : dict
        customer_id -> matrix index

    Returns
    -------
    repaired_solution : list[list[int]]
        Complete repaired solution
    """
    repaired_solution = copy.deepcopy(partial_solution)

    for cid in removed_customers:
        best_route_idx = None
        best_position = None
        best_extra_cost = float("inf")

        # Try inserting into all existing routes
        for r_idx, route in enumerate(repaired_solution):
            old_cost = compute_route_distance(route, instance, cid_to_idx)

            for pos in range(len(route) + 1):
                candidate_route = route[:pos] + [cid] + route[pos:]

                if check_feasibility(candidate_route, instance, cid_to_idx):
                    new_cost = compute_route_distance(candidate_route, instance, cid_to_idx)
                    extra_cost = new_cost - old_cost

                    if extra_cost < best_extra_cost:
                        best_extra_cost = extra_cost
                        best_route_idx = r_idx
                        best_position = pos

        # If no feasible insertion in existing routes, create a new route
        if best_route_idx is None:
            new_route = [cid]
            if check_feasibility(new_route, instance, cid_to_idx):
                repaired_solution.append(new_route)
            else:
                raise ValueError(f"Customer {cid} cannot be inserted feasibly.")
        else:
            repaired_solution[best_route_idx].insert(best_position, cid)

    return repaired_solution


# 5. Total solution distance

# This is useful for ALNS acceptance and comparison.

def compute_solution_distance(solution, instance, cid_to_idx):
    """
    Compute total distance of a routing solution.
    """
    total = 0.0
    for route in solution:
        total += compute_route_distance(route, instance, cid_to_idx)
    return total


# 1. Weighted operator selection
def weighted_choice(weights):
    """
    Select one operator name according to its weight.

    Parameters
    ----------
    weights : dict
        Example: {"random": 1.0, "worst": 1.0}

    Returns
    -------
    str
        Selected operator name
    """
    names = list(weights.keys())
    values = list(weights.values())

    total = sum(values)
    r = random.uniform(0, total)

    cumulative = 0.0
    for name, value in zip(names, values):
        cumulative += value
        if r <= cumulative:
            return name

    return names[-1]


# 2. Weight update rule
def update_weight(old_weight, reward, reaction_factor=0.2):
    """
    Update operator weight based on reward.

    Formula:
        new_weight = (1 - reaction_factor) * old_weight + reaction_factor * reward
    """
    return (1 - reaction_factor) * old_weight + reaction_factor * reward