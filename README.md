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
