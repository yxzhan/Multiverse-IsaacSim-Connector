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
