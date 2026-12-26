"""Mailu REST API CLI."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("mailu-cli")
except PackageNotFoundError:
    __version__ = "0.0.0"
