"""Service-layer exceptions. Routes (via handlers in main.py) turn them into HTTP responses."""


class ServiceError(Exception):
    """Base class for expected, user-facing service errors."""
    status_code = 400
    message = "The request could not be completed."

    def __init__(self, message: str | None = None) -> None:
        super().__init__(message or self.message)
        self.message = message or self.message


class InvalidObjectIdError(ServiceError):
    status_code = 422

    def __init__(self, field: str = "id") -> None:
        self.field = field
        super().__init__(f"'{field}' is not a valid ID (expected a 24-character hexadecimal string).")


class RecordNotFoundError(ServiceError):
    """Also used when the record exists but belongs to another student, so its existence is never revealed."""
    status_code = 404

    def __init__(self, record: str = "Record") -> None:
        super().__init__(f"{record} not found.")


class DuplicateRecordError(ServiceError):
    status_code = 409
    message = "This record already exists."


class EmptyUpdateError(ServiceError):
    status_code = 422
    message = "Provide at least one field to update."
