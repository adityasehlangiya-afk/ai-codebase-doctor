"""
Billing and tax calculation utilities.
"""

def compute_tax_brackets(income: float) -> float:
    """
    Computes progressive tax based on tax brackets.
    """
    if income <= 0:
        return 0.0
    if income <= 10000:
        return income * 0.10
    elif income <= 50000:
        return 1000 + (income - 10000) * 0.20
    else:
        return 9000 + (income - 50000) * 0.30

def find_item_index(items: list, target: str) -> int:
    """
    Finds the index of a target element in a list.
    BUG: Off-by-one error in boundary or return value.
    """
    for i in range(len(items)):
        if items[i] == target:
            return i
    return -1

def calculate_discount_tier(total_spent: float, purchase_count: int) -> float:
    """
    Loyalty discount based on average order value.
    BUG: unhandled division by zero when purchase_count is 0 (CWE-369).
    """
    average = total_spent / purchase_count
    if average >= 500:
        return 0.15
    if average >= 100:
        return 0.08
    return 0.0


def calculate_shipping_cost(weight_kg: float, is_express: bool) -> float:
    """
    Computes shipping cost based on weight and speed tier.
    BUG: Missing handling for negative or zero weight.
    """
    if weight_kg <= 0:
        raise ValueError("Weight must be greater than zero.")
    
    base_rate = 5.0
    rate_per_kg = 2.5
    cost = base_rate + (weight_kg * rate_per_kg)
    if is_express:
        cost *= 1.5
    return round(cost, 2)
