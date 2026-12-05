# Placeholder palm models

These Hi3D exports are temporary assets for developing the estate scene.

| Asset | Geometry check |
| --- | --- |
| `healthy.glb` | Original Hi3D export with three separate palms in one GLB mesh. About 1.89 million triangles. |
| `healthy-single.glb` | The middle palm from the healthy export, with its embedded color texture and about 138,000 triangles. Used for close-up palms in the estate view. |
| `yellowing.glb` | One main palm with smaller disconnected geometry. About 311,000 triangles. |
| `wilted.glb` | One main palm with smaller disconnected geometry. Placeholder for the collapsed variant in G-04. About 296,000 triangles. |

The checks cover GLB structure and mesh connectivity. Appearance, scale, pivots and browser performance still need review before integration.

## Drone assets

- `drone.glb` is the textured assembled drone for the survey animation. It is a single connected mesh.
- `../../../assets/source/drone/drone-segmented-obj.zip` contains eight editable OBJ pieces. Several propellers share a mesh with their arms. This export needs further separation for independent rotor animation.
