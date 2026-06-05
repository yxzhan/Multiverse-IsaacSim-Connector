from ._bootstrap import ensure_clientpy_on_path

ensure_clientpy_on_path()

from .publisher import ScenePublisher  # noqa: E402 - must follow bootstrap

__all__ = ["ScenePublisher"]
