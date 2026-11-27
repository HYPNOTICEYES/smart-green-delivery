"""Flask web server for the Smart & Green Delivery Calculator."""

from flask import Flask, jsonify, render_template, request

from calculator import calculate_delivery
from exceptions import InvalidInputError, InvalidVehicleConstraintError

app = Flask(__name__)


@app.route("/", methods=["GET"])
def index():
    """Render the calculator web interface."""
    return render_template("index.html")


@app.route("/api/calculate", methods=["POST"])
def api_calculate():
    """Calculate delivery cost and carbon footprint from JSON payload."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return (
            jsonify(
                {
                    "error": "InvalidInputError",
                    "message": "Request body must be a valid JSON object.",
                }
            ),
            400,
        )

    weight = data.get("weight")
    distance = data.get("distance")
    vehicle_type = data.get("vehicle_type")
    is_peak_hour = data.get("is_peak_hour")

    try:
        result = calculate_delivery(
            weight=weight,
            distance=distance,
            vehicle_type=vehicle_type,
            is_peak_hour=is_peak_hour,
        )
    except InvalidInputError as exc:
        return jsonify({"error": "InvalidInputError", "message": str(exc)}), 400
    except InvalidVehicleConstraintError as exc:
        return (
            jsonify({"error": "InvalidVehicleConstraintError", "message": str(exc)}),
            422,
        )

    return (
        jsonify(
            {
                "shipping_cost": result["shipping_cost"],
                "carbon_footprint": result["carbon_footprint"],
                "vehicle_type": vehicle_type,
                "is_peak_hour": is_peak_hour,
            }
        ),
        200,
    )


if __name__ == "__main__":
    app.run(debug=True, port=5000)
