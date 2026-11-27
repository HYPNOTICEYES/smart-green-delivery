"""Business logic for the Smart & Green Delivery Calculator."""

import math
from typing import Any, Dict

from exceptions import InvalidInputError, InvalidVehicleConstraintError

BASE_WEIGHT_FEE = 40.0
EXTRA_WEIGHT_FEE_PER_KG = 15.0
BASE_DISTANCE_LIMIT_KM = 50.0
EXTRA_DISTANCE_FEE_PER_KM = 2.5
PEAK_HOUR_MULTIPLIER = 1.25

VEHICLE_SPECS: Dict[str, Dict[str, Any]] = {
    "EV_BIKE": {
        "max_weight_kg": 15.0,
        "max_distance_km": 30.0,
        "carbon_per_km": 0.015,
        "discount_rate": 0.10,
    },
    "STANDARD_VAN": {
        "max_weight_kg": 500.0,
        "max_distance_km": None,
        "carbon_per_km": 0.180,
        "discount_rate": 0.0,
    },
}


def _validate_positive_number(value: Any, field_name: str) -> float:
    """Validate that value is a finite number strictly greater than zero."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise InvalidInputError(f"'{field_name}' must be a valid number.")

    numeric_value = float(value)
    if math.isnan(numeric_value) or math.isinf(numeric_value):
        raise InvalidInputError(f"'{field_name}' cannot be NaN or Infinity.")
    if numeric_value <= 0:
        raise InvalidInputError(f"'{field_name}' must be greater than 0.")

    return numeric_value


def _validate_inputs(
    weight: Any,
    distance: Any,
    vehicle_type: Any,
    is_peak_hour: Any,
) -> tuple[float, float, str, bool]:
    """Rule 4: Validate all input parameters before applying business rules."""
    valid_weight = _validate_positive_number(weight, "weight")
    valid_distance = _validate_positive_number(distance, "distance")

    if not isinstance(vehicle_type, str) or vehicle_type not in VEHICLE_SPECS:
        raise InvalidInputError(
            "'vehicle_type' must be either 'EV_BIKE' or 'STANDARD_VAN'."
        )

    if not isinstance(is_peak_hour, bool):
        raise InvalidInputError("'is_peak_hour' must be a boolean (True or False).")

    return valid_weight, valid_distance, vehicle_type, is_peak_hour


def _check_vehicle_constraints(
    weight: float,
    distance: float,
    vehicle_type: str,
) -> Dict[str, Any]:
    """Rule 2: Verify weight and distance against the chosen vehicle's limits."""
    spec = VEHICLE_SPECS[vehicle_type]
    max_weight = spec["max_weight_kg"]
    max_distance = spec["max_distance_km"]

    if weight > max_weight:
        raise InvalidVehicleConstraintError(
            f"{vehicle_type} cannot carry more than {max_weight:g} kg "
            f"(received {weight:g} kg)."
        )

    if max_distance is not None and distance > max_distance:
        raise InvalidVehicleConstraintError(
            f"{vehicle_type} cannot travel further than {max_distance:g} km "
            f"(received {distance:g} km)."
        )

    return spec


def _calculate_base_fee(weight: float, distance: float) -> float:
    """Rule 1: Compute base shipping fee from weight (ceil) and excess distance."""
    if weight <= 1.0:
        weight_fee = BASE_WEIGHT_FEE
    else:
        extra_kg = math.ceil(weight) - 1
        weight_fee = BASE_WEIGHT_FEE + (extra_kg * EXTRA_WEIGHT_FEE_PER_KG)

    if distance <= BASE_DISTANCE_LIMIT_KM:
        distance_fee = 0.0
    else:
        distance_fee = (distance - BASE_DISTANCE_LIMIT_KM) * EXTRA_DISTANCE_FEE_PER_KM

    return weight_fee + distance_fee


def calculate_delivery(
    weight: float,
    distance: float,
    vehicle_type: str,
    is_peak_hour: bool,
) -> Dict[str, float]:
    """Calculate net shipping cost (THB) and carbon footprint (kgCO2e).

    Evaluation order:
      1. Rule 4: Input validation
      2. Rule 2: Vehicle constraints check
      3. Rule 1: Base fee calculation
      4. Rule 3: Peak-hour surge multiplier followed by Eco-Discount
    """
    valid_weight, valid_distance, valid_vehicle, valid_peak = _validate_inputs(
        weight, distance, vehicle_type, is_peak_hour
    )

    spec = _check_vehicle_constraints(valid_weight, valid_distance, valid_vehicle)

    base_fee = _calculate_base_fee(valid_weight, valid_distance)

    # Rule 3: Apply peak hour surge first, then apply Eco-Discount.
    fee_after_surge = base_fee * PEAK_HOUR_MULTIPLIER if valid_peak else base_fee
    net_shipping_cost = fee_after_surge * (1.0 - spec["discount_rate"])

    carbon_footprint = valid_distance * spec["carbon_per_km"]

    return {
        "shipping_cost": round(net_shipping_cost, 2),
        "carbon_footprint": round(carbon_footprint, 3),
    }
