"""Custom exceptions for the Smart & Green Delivery Calculator."""


class DeliveryCalculatorError(Exception):
    """Base exception for all delivery calculation errors."""


class InvalidInputError(DeliveryCalculatorError):
    """Raised when input values fail type, range, or domain validation."""


class InvalidVehicleConstraintError(DeliveryCalculatorError):
    """Raised when shipment weight or distance exceeds vehicle limits."""
