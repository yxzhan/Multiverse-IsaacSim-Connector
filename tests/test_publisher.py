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
