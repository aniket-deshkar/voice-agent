class DomainError(Exception):
    code = "DOMAIN_ERROR"
    status_code = 400

    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)


class NotFoundError(DomainError):
    code = "NOT_FOUND"
    status_code = 404


class InvalidStateTransitionError(DomainError):
    code = "INVALID_APPOINTMENT_TRANSITION"
    status_code = 409


class ProviderError(DomainError):
    code = "PROVIDER_UNAVAILABLE"
    status_code = 502


class DuplicateWebhookError(DomainError):
    code = "DUPLICATE_WEBHOOK"
    status_code = 200
