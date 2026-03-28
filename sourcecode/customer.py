import random
from dataclasses import dataclass
from typing import Dict, Optional, Tuple


@dataclass
class CustomerProfile:
    cid: int
    x: float
    y: float
    preferred_slot: int  # 1, 2, or 3


# Slot mapping (can reuse later)
TIME_SLOTS = {
    1: (6, 12),   # morning
    2: (12, 18),  # afternoon
    3: (18, 20)   # evening
}


def generate_customer_profiles(
    n_customers: int,
    coord_min: float = 0,
    coord_max: float = 100,
    seed: Optional[int] = 42
) -> Dict[int, CustomerProfile]:
    """
    Generate customer master profiles with:
    - fixed location
    - preferred delivery time slot
    """
    if seed is not None:
        random.seed(seed)

    customers = {}

    for cid in range(1, n_customers + 1):
        # Generate location
        x = random.uniform(coord_min, coord_max)
        y = random.uniform(coord_min, coord_max)

        # Assign preferred time slot
        preferred_slot = random.choice([1, 2, 3])

        customers[cid] = CustomerProfile(
            cid=cid,
            x=x,
            y=y,
            preferred_slot=preferred_slot
        )

    return customers