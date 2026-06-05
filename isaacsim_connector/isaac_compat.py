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
