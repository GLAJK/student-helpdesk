"""Errors the services raise. They know nothing about HTTP.

Only src/student_helpdesk/api/errors.py maps them to status codes."""


class AppError(Exception):
    """A problem we expect and can explain to the caller in one safe sentence."""

    code = "app_error"

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class NotFoundError(AppError):
    code = "not_found"


class UnavailableError(AppError):
    """An outside service we depend on (the LLM) is not answering."""

    code = "unavailable"


class UnsupportedFileError(AppError):
    """Not an accepted type, or the content does not match the name."""

    code = "unsupported_file"


class FileTooLargeError(AppError):
    code = "file_too_large"


class EmptyDocumentError(AppError):
    """The file was accepted but no text could be read from it."""

    code = "empty_document"
