import alns_supporting_functions as alsn_sup_funs
import clarke_wright as clr_wr
import copy
import random
import math

# 3. ALNS optimization function

def alns_optimize(
    instance,
    max_iterations=500,
    remove_fraction=0.2,
    seed=42,
    verbose=True
):
    """
    Optimize VRPTW routes using ALNS.

    Parameters
    ----------
    instance : dict
        Output from build_vrptw_instance()
    max_iterations : int
        Number of ALNS iterations
    remove_fraction : float
        Fraction of customers to remove in each destroy step
    seed : int
        Random seed
    verbose : bool
        Print progress if True

    Returns
    -------
    dict
        {
            "best_solution": ...,
            "best_cost": ...,
            "current_solution": ...,
            "current_cost": ...,
            "history": [...],
            "destroy_weights": {...},
            "repair_weights": {...}
        }
    """
    random.seed(seed)

    cid_to_idx, idx_to_cid = alsn_sup_funs.build_customer_index_maps(instance)

    # -------------------------------------------------
    # Step 1: initial solution from Clarke-Wright
    # -------------------------------------------------
    current_solution = clr_wr.clarke_wright_initial_solution(instance)
    current_cost = alsn_sup_funs.compute_solution_distance(current_solution, instance, cid_to_idx)

    best_solution = copy.deepcopy(current_solution)
    best_cost = current_cost

    if verbose:
        print(f"[CW] Initial solution: {len(current_solution)} routes, distance = {current_cost:.4f}")

    # -------------------------------------------------
    # Step 2: operator pools and initial weights
    # -------------------------------------------------
    destroy_weights = {
        "random": 1.0,
        "worst": 1.0,
    }

    repair_weights = {
        "greedy": 1.0,
    }

    history = [best_cost]

    n_customers = len(instance["ordered_customer_ids"])
    n_remove = max(1, math.ceil(remove_fraction * n_customers))

    # -------------------------------------------------
    # Step 3: ALNS iterations
    # -------------------------------------------------
    for it in range(1, max_iterations + 1):
        destroy_op = alsn_sup_funs.weighted_choice(destroy_weights)
        repair_op = alsn_sup_funs.weighted_choice(repair_weights)

        # Destroy
        partial_solution, removed_customers = alsn_sup_funs.destroy_solution(
            solution=current_solution,
            instance=instance,
            cid_to_idx=cid_to_idx,
            n_remove=n_remove,
            method=destroy_op
        )

        # Repair
        if repair_op == "greedy":
            candidate_solution = alsn_sup_funs.repair_solution(
                partial_solution=partial_solution,
                removed_customers=removed_customers,
                instance=instance,
                cid_to_idx=cid_to_idx
            )
        else:
            raise ValueError(f"Unsupported repair operator: {repair_op}")

        # Compute candidate cost
        candidate_cost = alsn_sup_funs.compute_solution_distance(candidate_solution, instance, cid_to_idx)

        # -------------------------------------------------
        # Acceptance rule
        # -------------------------------------------------
        reward = 0.5  # default small reward for feasible candidate

        # Accept if better than current
        if candidate_cost < current_cost:
            current_solution = copy.deepcopy(candidate_solution)
            current_cost = candidate_cost
            reward = 3.0

        # Update best if better than best
        if candidate_cost < best_cost:
            best_solution = copy.deepcopy(candidate_solution)
            best_cost = candidate_cost
            reward = 5.0

        # -------------------------------------------------
        # Adapt weights
        # -------------------------------------------------
        destroy_weights[destroy_op] = alsn_sup_funs.update_weight(
            old_weight=destroy_weights[destroy_op],
            reward=reward
        )

        repair_weights[repair_op] = alsn_sup_funs.update_weight(
            old_weight=repair_weights[repair_op],
            reward=reward
        )

        history.append(best_cost)

        if verbose and (it % 50 == 0 or it == 1 or it == max_iterations):
            print(
                f"[ALNS] Iter {it:4d} | "
                f"current = {current_cost:.4f} | "
                f"best = {best_cost:.4f} | "
                f"destroy = {destroy_op} | "
                f"repair = {repair_op}"
            )

    return {
        "best_solution": best_solution,
        "best_cost": best_cost,
        "current_solution": current_solution,
        "current_cost": current_cost,
        "history": history,
        "destroy_weights": destroy_weights,
        "repair_weights": repair_weights,
    }
