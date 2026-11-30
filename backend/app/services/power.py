"""Battery / mains status from the Pi UPS HAT."""


def read_power() -> dict:
    """TODO(phase-hardware): read the UPS HAT over I2C (model not chosen yet)."""
    return {"plugged": True, "percent": 100, "fake": True}
