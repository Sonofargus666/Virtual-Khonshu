"""Nearest-neighbour text fitting for paletted (8-bit) and RGB(A) surfaces."""
def fit_pixel_width(pg, surface, max_width):
    width = surface.get_width()
    height = surface.get_height()
    target = max(1, int(max_width))
    if width <= target or width <= 0 or height <= 0:
        return surface
    # pygame.font.Font.render(..., False, ...) returns an 8-bit paletted
    # surface. smoothscale rejects it; scale supports it and retains pixel edges.
    return pg.transform.scale(surface, (target, max(1, round(height * target / width))))
