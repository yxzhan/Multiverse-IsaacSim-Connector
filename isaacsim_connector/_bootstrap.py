"""Put the bundled Multiverse-ClientPy submodule on sys.path."""
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.dirname(_HERE)
_CLIENTPY_DIR = os.path.join(_REPO_ROOT, "external", "Multiverse-ClientPy")


def ensure_clientpy_on_path() -> None:
    """Prepend the Multiverse-ClientPy submodule dir to sys.path.

    Raises ImportError with an actionable message if the submodule is missing.
    """
    marker = os.path.join(_CLIENTPY_DIR, "multiverse_client_py", "__init__.py")
    if not os.path.isfile(marker):
        raise ImportError(
            "Multiverse-ClientPy submodule not found at "
            f"{_CLIENTPY_DIR}. Run: git submodule update --init --recursive"
        )
    if _CLIENTPY_DIR not in sys.path:
        sys.path.insert(0, _CLIENTPY_DIR)
