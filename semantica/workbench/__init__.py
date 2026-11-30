"""Semantica ontology modeling workbench.

An optional add-on installed with ``pip install "semantica-cn[workbench]"``.
Importing this package is deliberately cheap: the web stack (FastAPI, uvicorn)
is loaded only when the command line actually serves, so neither
``semantica --help`` nor ``import semantica`` pays for it.
"""

from __future__ import annotations

__all__ = ["__version__", "main"]
__version__ = "0.1.0"


def __getattr__(name: str) -> object:
    """Resolve ``main`` lazily so the CLI module (and click) load on first use."""
    if name == "main":
        from semantica.workbench.cli import main

        return main
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
