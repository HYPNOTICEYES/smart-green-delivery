"""Unit and integration tests for Smart & Green Delivery Calculator."""

import math
import pytest

from app import app
from calculator import calculate_delivery
from exceptions import InvalidInputError, InvalidVehicleConstraintError


# ---------------------------------------------------------------------------
# Rule 4: Input Validation (Must execute first)
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("bad_weight", [0, -1, -0.001, float("nan"), float("inf"), float("-inf"), "5", None, True, False])
def test_invalid_weight_raises_invalid_input_error(bad_weight):
    with pytest.raises(InvalidInputError):
        calculate_delivery(bad_weight, 10.0, "EV_BIKE", False)


@pytest.mark.parametrize("bad_distance", [0, -5, -0.01, float("nan"), float("inf"), float("-inf"), "10", None, True, False])
def test_invalid_distance_raises_invalid_input_error(bad_distance):
    with pytest.raises(InvalidInputError):
        calculate_delivery(5.0, bad_distance, "STANDARD_VAN", False)


@pytest.mark.parametrize("bad_vehicle", ["DRONE", "ev_bike", "", None, 123])
def test_invalid_vehicle_type_raises_invalid_input_error(bad_vehicle):
    with pytest.raises(InvalidInputError):
        calculate_delivery(5.0, 10.0, bad_vehicle, False)


@pytest.mark.parametrize("bad_peak", ["true", "false", 1, 0, None])
def test_invalid_is_peak_hour_raises_invalid_input_error(bad_peak):
    with pytest.raises(InvalidInputError):
        calculate_delivery(5.0, 10.0, "EV_BIKE", bad_peak)


def test_input_validation_has_priority_over_vehicle_constraints():
    # Even though distance=100 exceeds EV_BIKE limit (30 km),
    # weight=-2 and NaN must trigger InvalidInputError first.
    with pytest.raises(InvalidInputError):
        calculate_delivery(-2.0, 100.0, "EV_BIKE", False)

    with pytest.raises(InvalidInputError):
        calculate_delivery(float("nan"), 100.0, "EV_BIKE", False)

    with pytest.raises(InvalidInputError):
        calculate_delivery(50.0, float("inf"), "EV_BIKE", False)


# ---------------------------------------------------------------------------
# Rule 2: Vehicle Constraints & Carbon Footprint
# ---------------------------------------------------------------------------
def test_ev_bike_constraints_exceeded():
    # Max weight is 15 kg
    with pytest.raises(InvalidVehicleConstraintError):
        calculate_delivery(15.01, 10.0, "EV_BIKE", False)

    # Max distance is 30 km
    with pytest.raises(InvalidVehicleConstraintError):
        calculate_delivery(5.0, 30.01, "EV_BIKE", False)


def test_ev_bike_at_exact_boundary_succeeds():
    # weight=15 -> 40 + 14*15 = 250; distance=30 -> 0 extra; discount 10% -> 225.00
    # carbon = 30 * 0.015 = 0.45
    result = calculate_delivery(15.0, 30.0, "EV_BIKE", False)
    assert result["shipping_cost"] == 225.00
    assert result["carbon_footprint"] == 0.450


def test_standard_van_constraints_exceeded():
    # Max weight is 500 kg
    with pytest.raises(InvalidVehicleConstraintError):
        calculate_delivery(500.01, 10.0, "STANDARD_VAN", False)


def test_standard_van_unlimited_distance_and_max_weight():
    # weight=500 -> 40 + 499*15 = 7525
    # distance=200 -> (200 - 50) * 2.5 = 375
    # total base = 7900.00; carbon = 200 * 0.180 = 36.0
    result = calculate_delivery(500.0, 200.0, "STANDARD_VAN", False)
    assert result["shipping_cost"] == 7900.00
    assert result["carbon_footprint"] == 36.000


# ---------------------------------------------------------------------------
# Rule 1: Base Fee (Weight ceiling & Distance > 50 km)
# ---------------------------------------------------------------------------
def test_base_fee_weight_under_or_equal_one_kg():
    # weight=0.5 -> 40, EV_BIKE 10% off -> 36.00
    res_half = calculate_delivery(0.5, 10.0, "EV_BIKE", False)
    assert res_half["shipping_cost"] == 36.00

    # weight=1.0 -> 40, STANDARD_VAN 0% off -> 40.00
    res_one = calculate_delivery(1.0, 10.0, "STANDARD_VAN", False)
    assert res_one["shipping_cost"] == 40.00


def test_base_fee_weight_ceiling_rule():
    # 1.1 kg -> ceil(1.1) = 2 -> 40 + (2 - 1)*15 = 55.00
    res = calculate_delivery(1.1, 10.0, "STANDARD_VAN", False)
    assert res["shipping_cost"] == 55.00

    # 2.0 kg -> ceil(2.0) = 2 -> 55.00
    res_exact = calculate_delivery(2.0, 10.0, "STANDARD_VAN", False)
    assert res_exact["shipping_cost"] == 55.00

    # 2.01 kg -> ceil(2.01) = 3 -> 40 + (3 - 1)*15 = 70.00
    res_over = calculate_delivery(2.01, 10.0, "STANDARD_VAN", False)
    assert res_over["shipping_cost"] == 70.00


def test_base_fee_distance_over_50_km():
    # distance=50 -> no extra fee -> 40.00
    res_50 = calculate_delivery(1.0, 50.0, "STANDARD_VAN", False)
    assert res_50["shipping_cost"] == 40.00

    # distance=52.5 -> 40 + (2.5 * 2.5) = 46.25
    res_52_5 = calculate_delivery(1.0, 52.5, "STANDARD_VAN", False)
    assert res_52_5["shipping_cost"] == 46.25


# ---------------------------------------------------------------------------
# Rule 3: Surge Pricing Order & Rounding
# ---------------------------------------------------------------------------
def test_peak_hour_surge_before_eco_discount():
    # weight=1.1 -> base=55
    # peak=True -> 55 * 1.25 = 68.75
    # EV_BIKE 10% discount -> 68.75 * 0.90 = 61.875 -> round(61.875, 2) = 61.88
    # carbon = 10 * 0.015 = 0.15
    res_ev_peak = calculate_delivery(1.1, 10.0, "EV_BIKE", True)
    assert res_ev_peak["shipping_cost"] == round(55 * 1.25 * 0.90, 2)
    assert res_ev_peak["carbon_footprint"] == 0.150

    # STANDARD_VAN with peak hour and >50 km distance:
    # weight=3.2 (ceil=4 -> 40 + 3*15 = 85), distance=60 ((60-50)*2.5 = 25) -> base=110
    # peak=True -> 110 * 1.25 = 137.50
    # carbon = 60 * 0.180 = 10.8
    res_van_peak = calculate_delivery(3.2, 60.0, "STANDARD_VAN", True)
    assert res_van_peak["shipping_cost"] == 137.50
    assert res_van_peak["carbon_footprint"] == 10.800


def test_carbon_footprint_rounding_three_decimals():
    # distance=1.234 km, EV_BIKE -> 1.234 * 0.015 = 0.01851 -> 0.019
    res_ev = calculate_delivery(1.0, 1.234, "EV_BIKE", False)
    assert res_ev["carbon_footprint"] == 0.019

    # distance=1.234 km, STANDARD_VAN -> 1.234 * 0.180 = 0.22212 -> 0.222
    res_van = calculate_delivery(1.0, 1.234, "STANDARD_VAN", False)
    assert res_van["carbon_footprint"] == 0.222


# ---------------------------------------------------------------------------
# Flask App Endpoint Tests
# ---------------------------------------------------------------------------
@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client


def test_index_route(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"Smart &amp; Green Delivery Calculator" in response.data


def test_api_calculate_success(client):
    response = client.post(
        "/api/calculate",
        json={
            "weight": 1.1,
            "distance": 10,
            "vehicle_type": "EV_BIKE",
            "is_peak_hour": False,
        },
    )
    assert response.status_code == 200
    data = response.get_json()
    assert data["shipping_cost"] == 49.50
    assert data["carbon_footprint"] == 0.150


def test_api_calculate_invalid_input_returns_400(client):
    response = client.post(
        "/api/calculate",
        json={
            "weight": -5,
            "distance": 10,
            "vehicle_type": "EV_BIKE",
            "is_peak_hour": False,
        },
    )
    assert response.status_code == 400
    data = response.get_json()
    assert data["error"] == "InvalidInputError"
    assert "message" in data


def test_api_calculate_vehicle_constraint_returns_422(client):
    response = client.post(
        "/api/calculate",
        json={
            "weight": 20,
            "distance": 10,
            "vehicle_type": "EV_BIKE",
            "is_peak_hour": False,
        },
    )
    assert response.status_code == 422
    data = response.get_json()
    assert data["error"] == "InvalidVehicleConstraintError"
    assert "message" in data


def test_api_calculate_malformed_json_returns_400(client):
    response = client.post(
        "/api/calculate",
        data="not-json",
        content_type="application/json",
    )
    assert response.status_code == 400
    data = response.get_json()
    assert data["error"] == "InvalidInputError"
