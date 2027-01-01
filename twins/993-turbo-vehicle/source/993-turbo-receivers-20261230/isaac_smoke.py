"""Run with Isaac Sim 6.3's standalone Python. Inspection only."""
from pathlib import Path

SCENE = Path(__file__).resolve().with_name("IsaacInspection.usda")
ENGINE = "/Turbo/Engine"


def reference_pose(stage):
    import numpy as np
    from pxr import Gf, Usd, UsdGeom, UsdPhysics

    root = stage.GetDefaultPrim()
    if not root or str(root.GetPath()) != "/Turbo" or not root.IsActive():
        raise ValueError("Expected active default prim /Turbo")
    if UsdGeom.GetStageMetersPerUnit(stage) != 1 or UsdGeom.GetStageUpAxis(stage) != "Z":
        raise ValueError("Expected metres and Z up")
    scene = UsdPhysics.Scene.Get(stage, "/Turbo/PhysicsScene")
    if not scene or not scene.GetPrim().IsActive():
        raise ValueError("Missing active physics scene")
    engine = stage.GetPrimAtPath(ENGINE)
    body = UsdPhysics.RigidBodyAPI(engine)
    if not body or not body.GetRigidBodyEnabledAttr().Get() or not body.GetKinematicEnabledAttr().Get():
        raise ValueError("Expected an enabled kinematic engine")
    old = stage.GetPrimAtPath(ENGINE + "/Carrier0")
    if old and old.IsActive():
        raise ValueError("Legacy Carrier0 is active")
    for name in ("Carrier17", "Bracket18", "Hardware19", "Mount21_L", "Mount21_R"):
        group = stage.GetPrimAtPath(f"{ENGINE}/SupportStudy/{name}")
        if not group or not any(p.IsA(UsdGeom.Mesh) for p in Usd.PrimRange(group)):
            raise ValueError(f"Missing support meshes under {name}")
    matrix = UsdGeom.XformCache().GetLocalToWorldTransform(engine)
    q = Gf.Transform(matrix).GetRotation().GetQuat()
    return np.array(matrix.ExtractTranslation()), np.array([q.GetReal(), *q.GetImaginary()])


def inspect(app):
    import numpy as np
    import omni.timeline
    import isaacsim.core.experimental.utils.stage as stage_utils
    from isaacsim.core.experimental.prims import RigidPrim
    from isaacsim.core.experimental.utils.backend import use_backend
    from isaacsim.core.simulation_manager import SimulationManager as sim

    opened, stage = stage_utils.open_stage(str(SCENE))
    if not opened or stage is None:
        raise RuntimeError(f"Cannot open {SCENE}")
    for _ in range(600):
        app.update()
        if not stage_utils.is_stage_loading():
            break
    else:
        raise TimeoutError("Stage still loading after 600 updates")

    xyz, quat = reference_pose(stage)
    engine = RigidPrim(paths=ENGINE)
    timeline = omni.timeline.get_timeline_interface()
    samples = 0
    try:
        timeline.play()
        app.update()
        start = last = sim.get_num_physics_steps()
        t0 = previous = sim.get_simulation_time()
        for _ in range(240):
            app.update()
            step, time = sim.get_num_physics_steps(), sim.get_simulation_time()
            if not sim.is_simulating() or step == last:
                continue
            if step < last or not np.isfinite(time) or not time > previous:
                raise RuntimeError("Physics counters failed to advance together")
            if not engine.is_physics_tensor_entity_valid():
                raise RuntimeError("Missing live engine physics tensor")
            with use_backend("tensor", raise_on_unsupported=True, raise_on_fallback=True):
                positions, orientations = engine.get_world_poses()
            p, q = positions.numpy()[0], orientations.numpy()[0]
            if np.dot(quat, q) < 0:  # Equivalent quaternion sign.
                q = -q
            if not np.allclose([*p, *q], [*xyz, *quat], rtol=0, atol=1e-5):
                raise RuntimeError(f"Engine pose mismatch at step {step} for {p}, {q}")
            last, previous = step, time
            samples += 1
            if samples == 8:
                return f"{samples} stable poses, {step - start} physics steps, {time - t0:.6f} s"
        raise TimeoutError(f"Only {samples} distinct physics samples in 240 updates")
    finally:
        timeline.stop()
        app.update()


if __name__ == "__main__":
    from isaacsim import SimulationApp

    app = SimulationApp({"headless": True, "fast_shutdown": False})
    try:
        report = inspect(app)
    finally:
        app.close()
    print(f"PASS kinematic inspection only — {report}", flush=True)
