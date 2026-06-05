"""Read live world poses for a set of prim paths via Isaac's batched XFormPrim."""
from typing import List, Tuple

import numpy as np

from .isaac_compat import get_xform_prim_class


class PoseReader:
    """Batched world-pose reader over a fixed list of prim paths."""

    def __init__(self, prim_paths: List[str]) -> None:
        self._prim_paths = list(prim_paths)
        xform_prim_cls = get_xform_prim_class()
        # A list of paths creates a batched view (no regex expansion).
        self._view = xform_prim_cls(self._prim_paths)

    def get_world_poses(self) -> Tuple[np.ndarray, np.ndarray]:
        """Return (positions (N,3), quaternions (N,4) in (w,x,y,z))."""
        positions, orientations = self._view.get_world_poses()
        positions = np.asarray(positions, dtype=float).reshape(-1, 3)
        orientations = np.asarray(orientations, dtype=float).reshape(-1, 4)
        return positions, orientations
