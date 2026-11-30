from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("pavilion")
except PackageNotFoundError:
    __version__ = "1.0.11"
