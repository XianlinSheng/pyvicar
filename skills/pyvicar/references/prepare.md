# Turn a sketch or contour into a case

Start by inspecting the actual image or data. Separate what is visible, what can be measured and what must be assumed. For an open request give the user an editable generation script, a scaled preview and a short record of the chosen dimensions, motion law, timing, flow and numerical settings. Keep solver launch off unless requested. A geometry-only preparation can stop after exporting validated coordinates, axes and checks.

## From an image

1. Identify the axes, units, comparable views, outlines, landmarks, flow direction, pivot, initial pose and motion arrows or time labels. Read the legend. A wake contour, dimension line, dashed previous pose or projection can resemble a second body.
2. Calibrate each image axis from known ticks or a scale bar. Pixel y increases downward. For a ruler aligned with x use `x = x0 + (px-px0)*(x1-x0)/(px1-px0)`. Check the other axis independently. Fit a simple primitive to a clear sphere, cylinder or plate. For a measured contour, export ordered points, remove duplicated endpoints and compare a scaled overlay. Preserve the source. Ask for a missing view, physical scale or mesh when an accurate reconstruction depends on it.
3. One silhouette rarely determines depth or the full motion law. For a useful draft, choose an explicit 2D or 3D idealization, nondimensionalize unknown scales, and expose assumed parameters at the top of the script. Distinguish a prescribed trajectory from a dynamically responding body. For two labeled turning points, use their midpoint for the mean and half their separation for the amplitude. Intermediate poses alone cannot determine extrema or frequency.
4. Choose the correct [solid or membrane and angular axis](cases.md). Verify the full stroke and deformed bounds. Plot the geometry and grid in the same units with equal aspect, initial and extreme poses, pivot, flow arrow if known, and actual refinement boundaries. Label predicted and measured positions separately.

For example, suppose a sketch shows a cylinder of diameter 1 moving between centers (4,3.75) and (4,4.25). A sinusoid with amplitude .25 and mean y=4 covers y=3.25 to 4.75 including the radius. The upper fine boundary y=5.25 leaves ten .05-wide cells. velocity=1, Re=200 and St=.2 were assumptions. With the [velocity-amplitude convention](cases.md), the first half-period lasts 1.25.

## Check a closed 2D outline

If two strokes share endpoints, orient the second to return along the other side and include each shared endpoint only once. Check gaps between the strokes before joining. Preserve tips when resampling by subdividing edges individually.

For custom solids, inspect a filled plot with equal axis scales, grid lines, intended openings and at least one known inside and outside point. Test the ordered vertices before `append_solid_2d` and again on the corresponding written x,y layer. A loop can have positive area and good edge lengths while crossing itself.

```python
import numpy as np
from matplotlib.path import Path as Segment

def check_loop(xy):
    xy = np.asarray(xy, float)
    if xy.ndim != 2 or xy.shape[1] != 2 or len(xy) < 3 or not np.isfinite(xy).all():
        raise ValueError("Expected at least three finite x,y points")
    end = np.roll(xy, -1, axis=0)
    if np.any(np.all(xy == end, axis=1)):
        raise ValueError("Zero edge or repeated closing point")
    lo, hi = np.minimum(xy, end), np.maximum(xy, end)
    for i in range(len(xy) - 2):
        # Test each nonadjacent pair once, including the closing edge.
        stop = len(xy) - 1 if i == 0 else len(xy)
        other = slice(i + 2, stop)
        overlap = np.all((lo[other] <= hi[i]) & (hi[other] >= lo[i]), axis=1)
        for j in np.flatnonzero(overlap) + i + 2:
            edge = Segment([xy[i], end[i]])
            if edge.intersects_path(Segment([xy[j], end[j]]), filled=False):
                raise ValueError(f"Edges starting at indices {i} and {j} cross or touch")
    return xy
```

Use this screen on a single closed perimeter without a repeated endpoint. Check nonzero area, edge spacing, clearance and separate bodies independently. For an isolated solid compare the number of cell centers inside the outline with the solver’s initial `Number of BLANK Cells`. Include both z layers in 2D, allow for centers on the boundary, and inspect actual masks before measuring flow.

## From a digitized foil

Fit or identify the leading and trailing edges before choosing a pivot. For a foil with straight reference chord, `q = le + .25*(te-le)`. Convert both the coordinates and q to the same units. For a 200 mm chord in a 2D simulation measured in metres, use `local = (xy_mm-q_mm)*.001`. Measure spacing around the closed curve, including the seam. Resample by cumulative arclength if necessary, preserving important features. Keep the unreduced curve for comparison.

For exactly 60 in-plane cells per chord the shared spacing cannot be passed directly to the two-significant-digit z helper. Here `local_xy` is an ordered, resampled, floating N×2 array in metres centered on the quarter chord. Use a fresh Case, the [common imports](../SKILL.md) and a valid closed outline.

```python
import numpy as np
from pyvicar.grid.previewer import get_grid

chord, pivot = .2, np.array([1., 1.])
dx = chord / 60
for axis, high, end in (("x", 1.4, 2.6), ("y", 1.25, 2.)):
    c.refine_grid(axis, [.75-dx/4, high-dx/4, end], dx,
                  resample_n="none", lgrow=1.05, rgrow=1.05)
c.grid_2d(.0033)
x, y, z = [np.array(get_grid(c, a), copy=True) for a in "xyz"]
assert all(np.all(np.diff(a) > 0) for a in (x, y, z))
np.testing.assert_allclose(z, [0., .0033, .0066])
xy = local_xy + pivot
body, surf = c.append_solid_2d(xy.copy(), cycled=True)
body.position.centx, body.position.centy = pivot
```

**Avoid `c.show_grid` on a Case to be written or reused**. It can change the surface indices in place. For a headless preview use the measured node arrays and copies of the surface.

```python
import matplotlib.pyplot as plt

radius = np.linalg.norm(xy-pivot, axis=1).max()
fig, ax = plt.subplots(figsize=(8, 6), layout="constrained")
ax.vlines(x, y[0], y[-1], color="#bdd4db", lw=.35)
ax.hlines(y, x[0], x[-1], color="#bdd4db", lw=.35)
ax.add_patch(plt.Circle(pivot, radius, fill=False, ls="--", ec="#b14e30",
                        label="All-angle bound"))
ax.fill(*xy.T, color="#164562")
ax.scatter(*pivot, color="#ec8e27", zorder=3, label="Pitch axis")
ax.set(xlim=(.72, 1.42), ylim=(.73, 1.27), xlabel="x (m)", ylabel="y (m)")
ax.set_aspect("equal")
ax.legend()
fig.savefig("foil-grid.png", dpi=150)
plt.close(fig)
```

For pure pitch the entire body lies within the circle of radius `radius`. Add any heave and check positive margin against both refined ends in every direction. On each axis use `w = np.diff(nodes)` and `w[(nodes[:-1] < upper) & (nodes[1:] > lower)]` to check cells intersecting a swept interval plus the intended margin. Check the domain itself contains the interval. Use actual minimum spacing for [timestep and resource checks](run.md).
