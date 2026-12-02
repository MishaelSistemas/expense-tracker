"""Domain exceptions with user-facing messages in Spanish."""


class DomainError(Exception):
    """Base exception for all domain rule violations."""


class InvalidAmountError(DomainError):
    """Raised when an expense amount violates business limits."""


class InvalidCategoryError(DomainError):
    """Raised when a category is not among the allowed domain categories."""


class FutureDateError(DomainError):
    """Raised when an expense date is in the future relative to the current date."""


class InvalidBudgetError(DomainError):
    """Raised when a monthly budget amount is not strictly positive."""
