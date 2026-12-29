"""Reference timing check for the D-007 cold-start appliance bench."""

from decimal import Decimal


def hold_at_endpoint(deadline: Decimal, hold: Decimal, uncertainty: Decimal) -> bool:
    """Use seconds and an absolute error bound for the complete measured hold."""
    earliest = hold - uncertainty
    latest = hold + uncertainty
    return deadline - Decimal("0.10") <= earliest <= latest <= deadline
