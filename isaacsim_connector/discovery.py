"""Pure-USD discovery of Xform prims under given root paths."""
from typing import List, Sequence

from pxr import Usd, UsdGeom


def discover_xforms(stage: Usd.Stage, root_paths: Sequence[str]) -> List[str]:
    """Return ordered prim paths of all UsdGeom.Xform prims under root_paths.

    Depth-first pre-order within each root; roots processed in the given order;
    duplicates removed while preserving first-seen order. Missing roots are skipped.
    """
    seen = set()
    result: List[str] = []
    for root_path in root_paths:
        root_prim = stage.GetPrimAtPath(root_path)
        if not root_prim or not root_prim.IsValid():
            continue
        for prim in Usd.PrimRange(root_prim):
            if prim.IsA(UsdGeom.Xform):
                path = prim.GetPath().pathString
                if path not in seen:
                    seen.add(path)
                    result.append(path)
    return result
