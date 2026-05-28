"""Custom exceptions for rtk_error_sim."""


class RTKErrorSimError(Exception):
    """Base class for all rtk_error_sim errors."""


class ConfigError(RTKErrorSimError):
    """Raised when configuration is invalid or missing required fields."""


class UnknownModeError(RTKErrorSimError):
    """Raised when a state-machine transition targets an unregistered mode."""
