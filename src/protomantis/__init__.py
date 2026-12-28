try:
    # Written by setuptools-scm when the package is installed or built.
    from protomantis._version import __version__
except ImportError:
    # Source tree without the generated file.
    __version__ = '0.0.0+unknown'
