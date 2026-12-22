class DomainError(Exception):
    code = "DOMAIN_ERROR"
    status_code = 400

    def __init__(self, message: str, details: dict | None = None):
        self.message = message
        self.details = details or {}
        super().__init__(message)


class NotFoundError(DomainError):
    code = "NOT_FOUND"
    status_code = 404


class ConflictError(DomainError):
    code = "CONFLICT"
    status_code = 409


class InvalidDocumentError(DomainError):
    code = "INVALID_DOCUMENT"
    status_code = 400


class ArtifactCleanupError(DomainError):
    code = "ARTIFACT_CLEANUP_FAILED"
    status_code = 500


class SessionCommandError(DomainError):
    code = "SESSION_COMMAND_ERROR"
    status_code = 400


class ProviderUnavailableError(DomainError):
    code = "PROVIDER_UNAVAILABLE"
    status_code = 503

