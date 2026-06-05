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
