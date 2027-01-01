# Isaac Sim inspection smoke test

**Prepared locally. Isaac Sim execution remains unverified.** The script targets NVIDIA Isaac Sim 6.3.0 and its bundled Python 3.12 on a supported machine. NVIDIA lists Ubuntu 24.04 or 26.04 and Windows 11, with the GeForce RTX 4080 as the minimum GPU in its workstation table. Check the full [system requirements](https://docs.isaacsim.omniverse.nvidia.com/6.3.0/installation/requirements.html) and [Python environment instructions](https://docs.isaacsim.omniverse.nvidia.com/6.3.0/installation/install_python.html).

## Run in a private environment

Keep [isaac_smoke.py](isaac_smoke.py), IsaacInspection.usda (`IsaacInspection.usda`) and its relative sublayer EngineInBody.usdc (`EngineInBody.usdc`) together. From the Isaac Sim binary installation directory use the absolute local path to the script.

```sh
./python.sh /absolute/path/to/isaac_smoke.py
```

On Windows use `.\python.bat path\to\isaac_smoke.py`. The script opens the sibling stage headlessly. It does not save the stage, install packages or accept licence terms.

## What a pass means

- The active default prim is `/Turbo` in metres with Z up. The physics scene and enabled kinematic engine are present. Both mounts, bracket, carrier and hardware contain meshes. The legacy carrier is absent or inactive.
- Eight observations must each have a new physics step number and an advancing simulation clock. The engine pose comes from a valid physics tensor. The script rejects a backend fallback. The world position and unit quaternion must agree with the authored engine pose within 0.00001 per component, in metres for translation. Either quaternion sign is accepted. This numerical threshold serves only to detect drift in simulation.
- The script stops the timeline and closes the application on exit. Require a clean process exit and the printed `PASS kinematic inspection only` line. A kinematic pose is imposed. This check provides no evidence of physical mounting fit, contact, clearances, support stiffness, load transfer or stability under gravity.

## Local checks

Python syntax and the OpenUSD 25.11 preflight passed against the private stage. The reference pose was approximately (−2.667773, 0, 0.392917) m with identity rotation. Eight temporary session-layer changes were separately rejected, covering millimetres, Y up, disabled scene, disabled kinematic flag, disabled rigid body, active old carrier, missing support group and missing right mount. The stage was left unchanged. No Isaac Sim application, GPU, PhysX tensor query or simulation step was run here.

## NVIDIA 6.3.0 API references

The [standalone example](https://docs.isaacsim.omniverse.nvidia.com/6.3.0/core_api_tutorials/tutorial_core_hello_world.html) and [SimulationApp lifecycle](https://docs.isaacsim.omniverse.nvidia.com/6.3.0/py/source/extensions/isaacsim.simulation_app/docs/index.html) cover startup, import order, timeline playback, updates and shutdown. [Stage and backend utilities](https://docs.isaacsim.omniverse.nvidia.com/6.3.0/py/source/extensions/isaacsim.core.experimental.utils/docs/index.html) cover opening a local stage, checking loading status and requesting the tensor backend. [RigidPrim](https://docs.isaacsim.omniverse.nvidia.com/6.3.0/py/source/extensions/isaacsim.core.experimental.prims/docs/index.html) supplies live world poses and [SimulationManager](https://docs.isaacsim.omniverse.nvidia.com/6.3.0/py/source/extensions/isaacsim.core.simulation_manager/docs/index.html) supplies the physics step count and simulation time.
