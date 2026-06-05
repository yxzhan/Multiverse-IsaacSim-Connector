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
