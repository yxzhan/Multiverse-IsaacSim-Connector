"""Pure helpers: prim path <-> object name, and send_data flattening."""
from typing import Dict, List, Sequence, Tuple

import numpy as np


def prim_path_to_object_name(prim_path: str) -> str:
    """'/World/objects/box' -> 'World_objects_box' (strip leading '/', '/'->'_')."""
    return prim_path.lstrip("/").replace("/", "_")


def build_name_maps(
    prim_paths: Sequence[str],
) -> Tuple[Dict[str, str], Dict[str, str]]:
    """Return (path->name, name->path) for the given ordered prim paths.

    Raises ValueError if two distinct prim paths produce the same object name
    (i.e. an object-name collision), because Multiverse requires unique names.
    """
    path_to_name: Dict[str, str] = {}
    name_to_path: Dict[str, str] = {}
    for path in prim_paths:
        name = prim_path_to_object_name(path)
        if name in name_to_path and name_to_path[name] != path:
            raise ValueError(
                f"Object-name collision: '{name}' is produced by both "
                f"'{name_to_path[name]}' and '{path}'"
            )
        path_to_name[path] = name
        name_to_path[name] = path
    return path_to_name, name_to_path


def flatten_send_data(
    sim_time: float,
    positions: np.ndarray,
    quaternions: np.ndarray,
) -> List[float]:
    """Flatten poses into Multiverse send_data layout.

    Layout: [sim_time, p0x,p0y,p0z, q0w,q0x,q0y,q0z, p1x,...].
    positions: (N, 3); quaternions: (N, 4) in (w, x, y, z).
    """
    positions = np.asarray(positions, dtype=float).reshape(-1, 3)
    quaternions = np.asarray(quaternions, dtype=float).reshape(-1, 4)
    n = positions.shape[0]
    if quaternions.shape[0] != n:
        raise ValueError(
            f"positions ({n}) and quaternions ({quaternions.shape[0]}) count mismatch"
        )
    data: List[float] = [float(sim_time)]
    for i in range(n):
        data.extend(float(v) for v in positions[i])
        data.extend(float(v) for v in quaternions[i])
    return data
