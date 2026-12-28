from pyvicar.tools.miscellaneous import args


# make the slice contour
def create_slice(
    mesh,
    normal="z",
    origin=[None, None, None],
    clip=None,  # [x1, x2, y1, y2, z1, z2]
):
    x1, x2, y1, y2, z1, z2 = mesh.bounds
    origin = args.none_to_default(origin, [(x1 + x2) / 2, (y1 + y2) / 2, (z1 + z2) / 2])
    slice = mesh.slice(origin=origin, normal=normal)
    if clip is not None:
        clip = args.none_to_default(clip, [x1, x2, y1, y2, z1, z2])
        slice = slice.clip_box(clip, invert=False)

    return slice
