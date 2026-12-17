"""student-helpdesk: answers Delta University students' questions from its own documents."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("student-helpdesk")
except PackageNotFoundError:  # running from a source tree that was never installed
    __version__ = "0.0.0"

__all__ = ["__version__"]
