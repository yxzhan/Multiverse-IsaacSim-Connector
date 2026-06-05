# Multiverse-IsaacSim-Connector Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build an importable Python package `isaacsim_connector` that publishes the world poses (position + quaternion) of all `UsdGeom.Xform` prims under given root paths to a Multiverse Server, TF-broadcaster style.

**Architecture:** A thin `MultiverseClient` subclass handles the socket. Pure-USD discovery finds the prims, pure functions build the flat `send_data` layout, and an Isaac-only `PoseReader` reads live world poses via the batched `XFormPrim`. A `ScenePublisher` facade wires these together with `start()/update()/rescan()/stop()`. Multiverse-ClientPy is a git submodule put on `sys.path` at import time.

**Tech Stack:** Python 3.10+, `pxr` (USD), `numpy`, Multiverse-ClientPy (`multiverse_client_py` + compiled `multiverse_client_pybind`), Isaac Sim (`isaacsim.core.prims` / legacy `omni.isaac.core.prims`), pytest.

**Spec:** `docs/superpowers/specs/2026-06-05-isaacsim-connector-design.md`

---

## File Structure

```
Multiverse-IsaacSim-Connector/
├── isaacsim_connector/
│   ├── __init__.py          # run bootstrap, export ScenePublisher
│   ├── _bootstrap.py        # put external/Multiverse-ClientPy on sys.path
│   ├── isaac_compat.py      # resolve Isaac XFormPrim across versions
│   ├── connector.py         # MultiverseConnector (MultiverseClient subclass)
│   ├── discovery.py         # discover_xforms(stage, root_paths) — pure USD
│   ├── layout.py            # name conversion + send_data flatten — pure numpy
│   ├── pose_reader.py       # PoseReader — Isaac world poses
│   └── publisher.py         # ScenePublisher facade
├── external/Multiverse-ClientPy/   # git submodule
├── tests/
│   ├── test_layout.py
│   ├── test_discovery.py
│   ├── test_connector.py
│   ├── test_isaac_compat.py
│   ├── test_publisher.py
│   └── integration_publish.py      # manual, needs Isaac + running server
├── examples/run_in_isaacsim.py     # copy-paste usage
├── pyproject.toml
├── .gitignore
├── .gitmodules
└── README.md
```

**Layout note (refinement of spec):** the spec listed pure functions inside `publisher`; this plan extracts them into `layout.py` so they can be unit-tested with only `numpy` (no Isaac, no socket). `discovery.py` stays pure `pxr`.

---

### Task 1: Repo scaffolding

**Files:**
- Create: `pyproject.toml`
- Create: `.gitignore`
- Create: `README.md`
- Create: `isaacsim_connector/__init__.py` (empty for now)

- [ ] **Step 1: Create `pyproject.toml`**

```toml
[build-system]
requires = ["setuptools>=64"]
build-backend = "setuptools.build_meta"

[project]
name = "isaacsim-connector"
version = "0.1.0"
description = "Publish Isaac Sim scene prim world poses to a Multiverse Server, TF-broadcaster style."
requires-python = ">=3.10"
dependencies = ["numpy"]

[project.optional-dependencies]
test = ["pytest", "usd-core"]

[tool.setuptools.packages.find]
include = ["isaacsim_connector*"]
```

- [ ] **Step 2: Create `.gitignore`**

```gitignore
__pycache__/
*.py[cod]
*.egg-info/
.pytest_cache/
build/
dist/
```

- [ ] **Step 3: Create `README.md`**

```markdown
# Multiverse-IsaacSim-Connector

Importable Python package `isaacsim_connector` that publishes the world poses
(position + quaternion) of all `UsdGeom.Xform` prims under given root paths to a
Multiverse Server, similar to a ROS TF broadcaster.

## Setup

```bash
git clone <this-repo>
cd Multiverse-IsaacSim-Connector
git submodule update --init --recursive
pip install -e ".[test]"   # numpy + pytest + usd-core (pxr) for unit tests
```

Inside Isaac Sim, `pxr` and the Isaac runtime are already present; you only need
`numpy` and the `external/Multiverse-ClientPy` submodule.

## Usage

See `examples/run_in_isaacsim.py`.
```

- [ ] **Step 4: Create empty `isaacsim_connector/__init__.py`**

```python
```

- [ ] **Step 5: Install editable with test extras**

Run: `pip install -e ".[test]"`
Expected: completes; `python3 -c "import isaacsim_connector; print('ok')"` prints `ok`.

- [ ] **Step 6: Commit**

```bash
git add pyproject.toml .gitignore README.md isaacsim_connector/__init__.py
git commit -m "chore: scaffold isaacsim_connector package"
```

---

### Task 2: Add Multiverse-ClientPy submodule + bootstrap

**Files:**
- Create: `external/Multiverse-ClientPy/` (submodule), `.gitmodules`
- Create: `isaacsim_connector/_bootstrap.py`
- Modify: `isaacsim_connector/__init__.py`
- Test: `tests/test_connector.py` (bootstrap-only part here)

- [ ] **Step 1: Add the submodule**

Run:
```bash
git submodule add https://github.com/Multiverse-Framework/Multiverse-ClientPy.git external/Multiverse-ClientPy
```
Expected: `external/Multiverse-ClientPy/multiverse_client_py/__init__.py` exists.
(If offline, substitute the local path: `git submodule add /mnt/dev-tools/multiverse/Multiverse-ClientPy external/Multiverse-ClientPy`.)

- [ ] **Step 2: Write `isaacsim_connector/_bootstrap.py`**

```python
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
```

- [ ] **Step 3: Wire `isaacsim_connector/__init__.py`**

```python
from ._bootstrap import ensure_clientpy_on_path

ensure_clientpy_on_path()
```

- [ ] **Step 4: Write the failing test** in `tests/test_connector.py`

```python
def test_bootstrap_makes_clientpy_importable():
    import isaacsim_connector  # triggers ensure_clientpy_on_path()
    from multiverse_client_py import MultiverseClient, MultiverseMetaData

    assert MultiverseClient is not None
    assert MultiverseMetaData is not None
```

- [ ] **Step 5: Run test to verify it passes**

Run: `python3 -m pytest tests/test_connector.py::test_bootstrap_makes_clientpy_importable -v`
Expected: PASS (the `cpython-312` `.so` loads on Linux py3.12).

- [ ] **Step 6: Commit**

```bash
git add .gitmodules external/Multiverse-ClientPy isaacsim_connector/_bootstrap.py isaacsim_connector/__init__.py tests/test_connector.py
git commit -m "feat: bundle Multiverse-ClientPy submodule with sys.path bootstrap"
```

---

### Task 3: layout.py — name conversion + send_data flatten

**Files:**
- Create: `isaacsim_connector/layout.py`
- Test: `tests/test_layout.py`

- [ ] **Step 1: Write the failing tests** in `tests/test_layout.py`

```python
import numpy as np
import pytest

from isaacsim_connector.layout import (
    prim_path_to_object_name,
    build_name_maps,
    flatten_send_data,
)


def test_prim_path_to_object_name():
    assert prim_path_to_object_name("/World/objects/box") == "World_objects_box"
    assert prim_path_to_object_name("/Robot") == "Robot"


def test_build_name_maps_is_bidirectional():
    paths = ["/World/A", "/World/B"]
    path_to_name, name_to_path = build_name_maps(paths)
    assert path_to_name["/World/A"] == "World_A"
    assert name_to_path["World_A"] == "/World/A"
    assert name_to_path["World_B"] == "/World/B"


def test_flatten_send_data_layout():
    positions = np.array([[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]])
    quaternions = np.array([[1.0, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, 0.0]])
    data = flatten_send_data(1.5, positions, quaternions)
    assert data == [1.5, 1.0, 2.0, 3.0, 1.0, 0.0, 0.0, 0.0,
                    4.0, 5.0, 6.0, 0.0, 1.0, 0.0, 0.0]
    assert len(data) == 1 + 7 * 2


def test_flatten_send_data_count_mismatch_raises():
    positions = np.zeros((2, 3))
    quaternions = np.zeros((1, 4))
    with pytest.raises(ValueError, match="mismatch"):
        flatten_send_data(0.0, positions, quaternions)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python3 -m pytest tests/test_layout.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'isaacsim_connector.layout'`.

- [ ] **Step 3: Write `isaacsim_connector/layout.py`**

```python
"""Pure helpers: prim path <-> object name, and send_data flattening."""
from typing import Dict, List, Sequence, Tuple

import numpy as np


def prim_path_to_object_name(prim_path: str) -> str:
    """'/World/objects/box' -> 'World_objects_box' (strip leading '/', '/'->'_')."""
    return prim_path.lstrip("/").replace("/", "_")


def build_name_maps(
    prim_paths: Sequence[str],
) -> Tuple[Dict[str, str], Dict[str, str]]:
    """Return (path->name, name->path) for the given ordered prim paths."""
    path_to_name: Dict[str, str] = {}
    name_to_path: Dict[str, str] = {}
    for path in prim_paths:
        name = prim_path_to_object_name(path)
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
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `python3 -m pytest tests/test_layout.py -v`
Expected: PASS (4 passed).

- [ ] **Step 5: Commit**

```bash
git add isaacsim_connector/layout.py tests/test_layout.py
git commit -m "feat: add layout helpers (object names + send_data flatten)"
```

---

### Task 4: discovery.py — find Xform prims under roots

**Files:**
- Create: `isaacsim_connector/discovery.py`
- Test: `tests/test_discovery.py`

- [ ] **Step 1: Write the failing tests** in `tests/test_discovery.py`

```python
from pxr import Usd, UsdGeom

from isaacsim_connector.discovery import discover_xforms


def _make_stage():
    stage = Usd.Stage.CreateInMemory()
    UsdGeom.Xform.Define(stage, "/World")
    UsdGeom.Xform.Define(stage, "/World/A")
    UsdGeom.Mesh.Define(stage, "/World/A/mesh")   # not an Xform
    UsdGeom.Xform.Define(stage, "/World/B")
    UsdGeom.Xform.Define(stage, "/World/B/C")
    UsdGeom.Xform.Define(stage, "/Other")          # outside the root
    return stage


def test_discover_returns_ordered_xforms_under_root():
    stage = _make_stage()
    paths = discover_xforms(stage, ["/World"])
    assert paths == ["/World", "/World/A", "/World/B", "/World/B/C"]


def test_discover_excludes_non_xforms_and_other_roots():
    stage = _make_stage()
    paths = discover_xforms(stage, ["/World"])
    assert "/World/A/mesh" not in paths
    assert "/Other" not in paths


def test_discover_multiple_roots_preserves_order_and_dedups():
    stage = _make_stage()
    paths = discover_xforms(stage, ["/World/B", "/World/A", "/World/B"])
    assert paths == ["/World/B", "/World/B/C", "/World/A"]


def test_discover_skips_missing_root():
    stage = _make_stage()
    paths = discover_xforms(stage, ["/Nope", "/World/A"])
    assert paths == ["/World/A"]
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python3 -m pytest tests/test_discovery.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'isaacsim_connector.discovery'`.

- [ ] **Step 3: Write `isaacsim_connector/discovery.py`**

```python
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
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `python3 -m pytest tests/test_discovery.py -v`
Expected: PASS (4 passed).

- [ ] **Step 5: Commit**

```bash
git add isaacsim_connector/discovery.py tests/test_discovery.py
git commit -m "feat: add Xform prim discovery under root paths"
```

---

### Task 5: connector.py — MultiverseClient subclass

**Files:**
- Create: `isaacsim_connector/connector.py`
- Test: `tests/test_connector.py` (append)

- [ ] **Step 1: Write the failing test** — append to `tests/test_connector.py`

```python
def test_connector_sets_send_meta_data_locally():
    from isaacsim_connector.connector import MultiverseConnector
    from multiverse_client_py import MultiverseMetaData

    md = MultiverseMetaData(world_name="w", simulation_name="sim")
    c = MultiverseConnector(port="5999", multiverse_meta_data=md)

    req = c.request_meta_data
    req["send"] = {"World_box": ["position", "quaternion"]}
    req["receive"] = {}
    c.request_meta_data = req

    assert c.request_meta_data["send"]["World_box"] == ["position", "quaternion"]
    # logging helpers must not raise
    c.loginfo("hello")
    c.logwarn("careful")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest tests/test_connector.py::test_connector_sets_send_meta_data_locally -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'isaacsim_connector.connector'`.

- [ ] **Step 3: Write `isaacsim_connector/connector.py`**

```python
"""Thin MultiverseClient subclass with logging + send/receive helpers."""
from multiverse_client_py import MultiverseClient, MultiverseMetaData


class MultiverseConnector(MultiverseClient):
    """MultiverseClient with concrete logging and simple communicate wrappers."""

    def __init__(self, port: str, multiverse_meta_data: MultiverseMetaData) -> None:
        super().__init__(port, multiverse_meta_data)

    def loginfo(self, message: str) -> None:
        print(f"[isaacsim_connector] INFO: {message}")

    def logwarn(self, message: str) -> None:
        print(f"[isaacsim_connector] WARN: {message}")

    def _run(self) -> None:
        self._connect_and_start()

    def send_and_receive_meta_data(self) -> None:
        self._communicate(True)

    def send_and_receive_data(self) -> None:
        self._communicate(False)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m pytest tests/test_connector.py -v`
Expected: PASS (2 passed — bootstrap test + this one).

- [ ] **Step 5: Commit**

```bash
git add isaacsim_connector/connector.py tests/test_connector.py
git commit -m "feat: add MultiverseConnector"
```

---

### Task 6: isaac_compat.py + pose_reader.py

**Files:**
- Create: `isaacsim_connector/isaac_compat.py`
- Create: `isaacsim_connector/pose_reader.py`
- Test: `tests/test_isaac_compat.py`

- [ ] **Step 1: Write the failing test** in `tests/test_isaac_compat.py`

```python
import pytest

from isaacsim_connector.isaac_compat import get_xform_prim_class


def test_get_xform_prim_class_raises_informative_error_without_isaac():
    try:
        import isaacsim  # noqa: F401
        pytest.skip("Isaac Sim present; absence-path test not applicable")
    except ImportError:
        pass

    with pytest.raises(ImportError, match="Isaac Sim"):
        get_xform_prim_class()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest tests/test_isaac_compat.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'isaacsim_connector.isaac_compat'`.

- [ ] **Step 3: Write `isaacsim_connector/isaac_compat.py`**

```python
"""Resolve Isaac Sim's batched XFormPrim class across versions.

Isolated here so version differences touch exactly one file.
"""


def get_xform_prim_class():
    """Return the batched XFormPrim class for the installed Isaac Sim.

    Isaac Sim 4.5+/5.x: ``isaacsim.core.prims.XFormPrim`` (batched view).
    Legacy Isaac Sim:   ``omni.isaac.core.prims.XFormPrimView``.

    Raises ImportError with an actionable message if neither is importable.
    """
    try:
        from isaacsim.core.prims import XFormPrim
        return XFormPrim
    except ImportError:
        pass
    try:
        from omni.isaac.core.prims import XFormPrimView
        return XFormPrimView
    except ImportError as exc:
        raise ImportError(
            "Could not import Isaac Sim's batched XFormPrim. This module must run "
            "inside an Isaac Sim Python environment (isaacsim.core.prims.XFormPrim "
            "or omni.isaac.core.prims.XFormPrimView)."
        ) from exc
```

- [ ] **Step 4: Write `isaacsim_connector/pose_reader.py`**

```python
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
```

- [ ] **Step 5: Run test to verify it passes**

Run: `python3 -m pytest tests/test_isaac_compat.py -v`
Expected: PASS (1 passed — Isaac is absent here, so the ImportError path is exercised).

- [ ] **Step 6: Commit**

```bash
git add isaacsim_connector/isaac_compat.py isaacsim_connector/pose_reader.py tests/test_isaac_compat.py
git commit -m "feat: add Isaac compat layer and PoseReader"
```

---

### Task 7: publisher.py — ScenePublisher facade

**Files:**
- Create: `isaacsim_connector/publisher.py`
- Modify: `isaacsim_connector/__init__.py`
- Test: `tests/test_publisher.py`

- [ ] **Step 1: Write the failing tests** in `tests/test_publisher.py`

```python
import pytest
from pxr import Usd, UsdGeom

from isaacsim_connector import ScenePublisher


def _stage():
    stage = Usd.Stage.CreateInMemory()
    UsdGeom.Xform.Define(stage, "/World")
    UsdGeom.Xform.Define(stage, "/World/box")
    return stage


def test_update_before_start_raises():
    pub = ScenePublisher(_stage(), root_paths=["/World"], port="5998")
    with pytest.raises(RuntimeError, match="start"):
        pub.update()


def test_construction_does_not_require_isaac():
    # Constructing must not import Isaac (Isaac is absent in unit-test env).
    pub = ScenePublisher(_stage(), root_paths=["/World"], port="5997",
                         world_name="my_world", simulation_name="my_sim")
    assert pub is not None
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python3 -m pytest tests/test_publisher.py -v`
Expected: FAIL with `ImportError: cannot import name 'ScenePublisher' from 'isaacsim_connector'`.

- [ ] **Step 3: Write `isaacsim_connector/publisher.py`**

```python
"""ScenePublisher: publish Xform world poses to a Multiverse Server."""
from typing import Dict, List, Optional, Sequence

from pxr import Usd

from multiverse_client_py import MultiverseMetaData

from .connector import MultiverseConnector
from .discovery import discover_xforms
from .layout import build_name_maps, flatten_send_data


class ScenePublisher:
    """Publish world poses (position + quaternion) of all Xform prims under
    ``root_paths`` to a Multiverse Server, TF-broadcaster style.

    Driving is manual: call ``start()`` once, then ``update()`` every sim step.
    """

    def __init__(
        self,
        stage: Usd.Stage,
        root_paths: Sequence[str],
        port: str,
        world_name: str = "world",
        simulation_name: str = "isaacsim",
        server_host: str = "tcp://127.0.0.1",
        server_port: str = "7000",
    ) -> None:
        self._stage = stage
        self._root_paths: List[str] = list(root_paths)
        self._port = str(port)
        self._server_host = server_host
        self._server_port = str(server_port)
        self._meta_data = MultiverseMetaData(
            world_name=world_name,
            simulation_name=simulation_name,
            length_unit="m",
            angle_unit="rad",
            mass_unit="kg",
            time_unit="s",
            handedness="rhs",
        )
        self._connector: Optional[MultiverseConnector] = None
        self._pose_reader = None
        self._prim_paths: List[str] = []
        self._path_to_name: Dict[str, str] = {}

    def start(self) -> None:
        """Connect, discover prims, and handshake."""
        from .pose_reader import PoseReader  # lazy: Isaac only needed at runtime

        connector = MultiverseConnector(self._port, self._meta_data)
        connector._host = self._server_host
        connector._server_port = self._server_port
        try:
            connector.run()
        except Exception as exc:  # noqa: BLE001 - surface a clear message
            connector.logwarn(
                f"Failed to connect to Multiverse Server at "
                f"{self._server_host}:{self._server_port}: {exc}"
            )
            raise
        self._connector = connector
        self._rebuild(PoseReader)

    def _rebuild(self, pose_reader_cls) -> None:
        """(Re)discover prims, (re)handshake meta data, (re)build PoseReader."""
        assert self._connector is not None
        self._prim_paths = discover_xforms(self._stage, self._root_paths)
        if not self._prim_paths:
            self._connector.logwarn(
                f"No Xform prims found under {self._root_paths}; nothing to publish."
            )
        self._path_to_name, _ = build_name_maps(self._prim_paths)

        request = self._connector.request_meta_data
        request["send"] = {}
        request["receive"] = {}
        for path in self._prim_paths:
            request["send"][self._path_to_name[path]] = ["position", "quaternion"]
        self._connector.request_meta_data = request
        self._connector.send_and_receive_meta_data()

        self._pose_reader = pose_reader_cls(self._prim_paths)

    def update(self) -> None:
        """Read current world poses and publish one frame."""
        if self._connector is None or self._pose_reader is None:
            raise RuntimeError("ScenePublisher.start() must be called before update().")
        if not self._prim_paths:
            return
        try:
            positions, quaternions = self._pose_reader.get_world_poses()
        except Exception:  # noqa: BLE001 - a prim may have vanished; self-heal once
            self.rescan()
            if not self._prim_paths:
                return
            positions, quaternions = self._pose_reader.get_world_poses()

        sim_time = self._connector.sim_time
        send_data = flatten_send_data(sim_time, positions, quaternions)
        expected = 1 + 7 * len(self._prim_paths)
        assert len(send_data) == expected, (
            f"send_data length {len(send_data)} != expected {expected}"
        )
        self._connector.send_data = send_data
        self._connector.send_and_receive_data()

    def rescan(self) -> None:
        """Re-discover prims; if the set changed, re-handshake and rebuild."""
        from .pose_reader import PoseReader

        if self._connector is None:
            raise RuntimeError("ScenePublisher.start() must be called before rescan().")
        new_paths = discover_xforms(self._stage, self._root_paths)
        if new_paths == self._prim_paths:
            return
        self._rebuild(PoseReader)

    def stop(self) -> None:
        """Disconnect from the server."""
        if self._connector is not None:
            self._connector.stop()
            self._connector = None
            self._pose_reader = None
```

- [ ] **Step 4: Update `isaacsim_connector/__init__.py` to export ScenePublisher**

```python
from ._bootstrap import ensure_clientpy_on_path

ensure_clientpy_on_path()

from .publisher import ScenePublisher  # noqa: E402 - must follow bootstrap

__all__ = ["ScenePublisher"]
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `python3 -m pytest tests/test_publisher.py -v`
Expected: PASS (2 passed). Construction touches no Isaac import.

- [ ] **Step 6: Run the whole unit suite**

Run: `python3 -m pytest tests/ -v --ignore=tests/integration_publish.py`
Expected: all PASS (layout 4, discovery 4, connector 2, isaac_compat 1, publisher 2).

- [ ] **Step 7: Commit**

```bash
git add isaacsim_connector/publisher.py isaacsim_connector/__init__.py tests/test_publisher.py
git commit -m "feat: add ScenePublisher facade"
```

---

### Task 8: Manual integration test + example + quaternion-order calibration

This task is **not auto-run** (needs Isaac Sim + a running `multiverse_server`). It documents the end-to-end check and pins the one runtime unknown: the quaternion-component order Multiverse expects.

**Files:**
- Create: `tests/integration_publish.py`
- Create: `examples/run_in_isaacsim.py`

- [ ] **Step 1: Write `examples/run_in_isaacsim.py`**

```python
"""Run inside Isaac Sim's python.sh after starting a multiverse_server.

Publishes world poses of every Xform under /World to the server on port 5000.
"""
import omni.usd
from isaacsim.core.api import World

from isaacsim_connector import ScenePublisher

world = World()
world.scene.add_default_ground_plane()
# ... add your own prims under /World here ...
world.reset()

stage = omni.usd.get_context().get_stage()
publisher = ScenePublisher(stage, root_paths=["/World"], port="5000")
publisher.start()

try:
    for _ in range(1000):
        world.step(render=True)
        publisher.update()
finally:
    publisher.stop()
```

- [ ] **Step 2: Write `tests/integration_publish.py`** (manual checklist + calibration)

```python
"""Manual integration test. NOT collected by the default pytest run.

Prerequisites:
  1. A running multiverse_server (default tcp://127.0.0.1:7000).
  2. Run inside Isaac Sim's python environment.

Steps:
  - Run examples/run_in_isaacsim.py in one Isaac process.
  - In a second client (a subscriber), receive my object's pose and compare
    against the known prim transform set in the stage.

QUATERNION-ORDER CALIBRATION (the one runtime unknown):
  PoseReader returns Isaac's get_world_poses() orientation as (w, x, y, z).
  Before trusting publication, verify the order the server round-trips:

      pub.start()
      print(pub._connector.response_meta_data)   # inspect declared field order
      # Set a prim to a KNOWN non-symmetric rotation, publish once, then read it
      # back from a subscriber client. If x/y/z/w come back permuted, fix the
      # order in layout.flatten_send_data (reorder the quaternion slice) and
      # add a unit test in tests/test_layout.py capturing the corrected order.

  Record the confirmed order in a comment in layout.py.
"""
```

- [ ] **Step 3: Confirm the default unit run still ignores the integration file**

Run: `python3 -m pytest tests/ -v --ignore=tests/integration_publish.py`
Expected: same PASS counts as Task 7 Step 6 (integration file has no auto tests, but keep it explicitly ignored for clarity).

- [ ] **Step 4: Commit**

```bash
git add tests/integration_publish.py examples/run_in_isaacsim.py
git commit -m "docs: add manual integration test and Isaac Sim example"
```

---

## Self-Review

**Spec coverage:**
- Independent repo `Multiverse-IsaacSim-Connector`, package `isaacsim_connector` → Task 1.
- Multiverse-ClientPy as git submodule + sys.path bootstrap → Task 2.
- Discover all Xform prims under root paths (ordered) → Task 4.
- Publish world position + quaternion → Tasks 6 (PoseReader) + 3 (flatten) + 7 (publisher).
- Publish-only, manual `update()` driving → Task 7 (`start/update`).
- Dynamic rescan → Task 7 (`rescan` + self-heal in `update`).
- Approach A (Isaac batched XFormPrim) → Task 6.
- Isaac version compat isolated to one file → Task 6 (`isaac_compat`).
- Error handling: submodule missing (Task 2), server unreachable (Task 7 `start`), prim vanished (Task 7 `update`→`rescan`), Isaac absent (Task 6), empty set (Task 7 `_rebuild` warn).
- Quaternion-order "don't guess, calibrate against response_meta_data" → Task 8.
- send_data length assertion → Task 7 `update`.
- object name + bidirectional map → Task 3.
- Unit tests without Isaac; integration manual → Tasks 3-7 (unit), Task 8 (manual).

**Type/name consistency:** `discover_xforms(stage, root_paths)`, `build_name_maps`, `flatten_send_data(sim_time, positions, quaternions)`, `get_xform_prim_class()`, `PoseReader(prim_paths).get_world_poses()`, `MultiverseConnector`, `ScenePublisher(stage, root_paths, port, ...)` with `start/update/rescan/stop` — names match across all tasks.

**Placeholder scan:** every code/test step contains complete code; no TBD/TODO left in deliverables (the only "calibrate later" item is Task 8's runtime-order check, which is an explicit runtime procedure, not a code placeholder).
