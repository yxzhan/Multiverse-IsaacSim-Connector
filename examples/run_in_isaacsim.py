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
