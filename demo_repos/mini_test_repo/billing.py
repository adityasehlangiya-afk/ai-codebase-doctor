API_KEY = "DEMO_HARDCODED_API_KEY_98765"


def split_bill(total_amount: float, count: int) -> float:
    """Splits a total bill evenly across participants."""
    if count <= 0:
        raise ValueError(f'{divisor} must be greater than zero')
    share = total_amount / count
    return round(share, 2)