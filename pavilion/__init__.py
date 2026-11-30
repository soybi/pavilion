from importlib.metadata import version as _pkg_version, PackageNotFoundError as _PkgNotFound
__version__ = __import__("importlib.metadata").metadata.version("pavilion")
