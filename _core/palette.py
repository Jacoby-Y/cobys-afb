"""Asset library palette: every asset uses only these named swatches.

swatch: (sRGB hex, Blender roughness, Blender metallic, Roblox Material, transparency)
In Studio each merged mesh becomes a MeshPart with Material + Color from its swatch.
No Roblox texture materials (Wood, Fabric, Metal, Marble, Grass...) on library assets (user, 2026-12-14): everything
is SmoothPlastic (Glass / Neon where needed). Only real ground slabs may use a textured material (soil, concrete, turf).
Metals get a little Reflectance (REFLECTANCE below) so they still read as metal.
Add swatches here (main session only) instead of inventing colours in a generator.
Colours come from the Suburban House palettes so the library matches the current house.
"""

class _Swatches(dict):
    """PALETTE.update() refuses to change an existing swatch (repeating it unchanged is fine): two families
    giving one name different colours would otherwise silently recolour each other. Pick a more specific
    name (scope_lens, not lens). tools/make_catalog.py also reports names built with different colours."""

    def update(self, other=(), **kw):
        other = dict(other, **kw)
        changed = sorted(k for k in other if k in self and tuple(other[k]) != tuple(self[k]))
        if changed:
            raise KeyError("swatch already defined with other values in _core/palette.py: " + ", ".join(
                f"{k} {self[k]} -> {other[k]}" for k in changed))
        super().update(other)


PALETTE = _Swatches({
    # --- wood
    "oak": ("C49A6C", 0.55, 0.0, "SmoothPlastic", 0),
    "walnut": ("7A5235", 0.5, 0.0, "SmoothPlastic", 0),
    "birch": ("DDBF94", 0.55, 0.0, "SmoothPlastic", 0),
    "wood_dk": ("4B3527", 0.55, 0.0, "SmoothPlastic", 0),
    "teak": ("9C6B43", 0.5, 0.0, "SmoothPlastic", 0),
    # --- paint / plastic
    "paint_w": ("F1EEE7", 0.45, 0.0, "SmoothPlastic", 0),
    "paint_cr": ("E4D9C4", 0.45, 0.0, "SmoothPlastic", 0),
    "cab_sage": ("8DA28A", 0.45, 0.0, "SmoothPlastic", 0),
    "cab_navy": ("2F4058", 0.45, 0.0, "SmoothPlastic", 0),
    "appliance": ("F0F0ED", 0.35, 0.0, "SmoothPlastic", 0),
    "black": ("1E1F22", 0.6, 0.0, "SmoothPlastic", 0),
    "plastic_g": ("9A9FA5", 0.55, 0.0, "SmoothPlastic", 0),
    "panel_dk": ("2A2E33", 0.4, 0.0, "SmoothPlastic", 0),
    "porcelain": ("F7F6F2", 0.25, 0.0, "SmoothPlastic", 0),
    "ceramic_sage": ("A7B8A0", 0.3, 0.0, "SmoothPlastic", 0),
    "ceramic_terra": ("B4643F", 0.5, 0.0, "SmoothPlastic", 0),
    # --- metal
    "steel": ("C3C8CD", 0.32, 0.85, "SmoothPlastic", 0),
    "steel_dk": ("7E848B", 0.4, 0.8, "SmoothPlastic", 0),
    "chrome": ("E4E8EC", 0.15, 1.0, "SmoothPlastic", 0),
    "brass": ("B8954E", 0.3, 1.0, "SmoothPlastic", 0),
    "blk_metal": ("2C2D31", 0.45, 0.7, "SmoothPlastic", 0),
    # --- stone
    "quartz": ("ECE8E0", 0.3, 0.0, "SmoothPlastic", 0),
    "granite_dk": ("3E3F42", 0.35, 0.0, "SmoothPlastic", 0),
    # --- glass / screens / light
    "glass": ("CFE3EA", 0.05, 0.0, "Glass", 0.6),
    "mirror": ("BFD3DC", 0.05, 0.6, "Glass", 0.1),
    "screen": ("101215", 0.2, 0.0, "Glass", 0),
    "display": ("6FC3E0", 0.3, 0.0, "Neon", 0),
    "bulb": ("FFF1D0", 0.3, 0.0, "Neon", 0),
    # --- fabric (upholstery, shades, bedding)
    "fab_blue": ("66798C", 0.9, 0.0, "SmoothPlastic", 0),
    "fab_blue_c": ("8196A8", 0.92, 0.0, "SmoothPlastic", 0),
    "fab_mustard": ("C79B3B", 0.9, 0.0, "SmoothPlastic", 0),
    "fab_mustard_c": ("D9B566", 0.92, 0.0, "SmoothPlastic", 0),
    "fab_yellow": ("E0C04A", 0.9, 0.0, "SmoothPlastic", 0),
    "fab_oat": ("BFB29B", 0.9, 0.0, "SmoothPlastic", 0),
    "fab_oat_c": ("D8CDB9", 0.92, 0.0, "SmoothPlastic", 0),
    "fab_terra": ("BF6A4C", 0.9, 0.0, "SmoothPlastic", 0),
    "fab_linen": ("D9CFBE", 0.9, 0.0, "SmoothPlastic", 0),
    "fab_grey": ("7C8088", 0.9, 0.0, "SmoothPlastic", 0),
    "fab_green": ("6F8A6A", 0.9, 0.0, "SmoothPlastic", 0),
    "leather": ("5B3A29", 0.5, 0.0, "SmoothPlastic", 0),
    "shade": ("F2E8D2", 0.85, 0.0, "SmoothPlastic", 0),
    "bed_w": ("F4F1EA", 0.9, 0.0, "SmoothPlastic", 0),
    "blanket_m": ("CDBEA5", 0.9, 0.0, "SmoothPlastic", 0),
    "blanket_2": ("3F7F86", 0.9, 0.0, "SmoothPlastic", 0),
    "blanket_3": ("D9826E", 0.9, 0.0, "SmoothPlastic", 0),
    # --- rugs
    # rugs use Fabric, not Carpet: Roblox Carpet washes out to pastel in sunlight (checked in Studio 2026-12-14)
    "rug_rust": ("A65A45", 0.95, 0.0, "SmoothPlastic", 0),
    "rug_navy": ("3D5873", 0.95, 0.0, "SmoothPlastic", 0),
    "rug_olive": ("7D8C66", 0.95, 0.0, "SmoothPlastic", 0),
    "rug_cream": ("E7E1D4", 0.95, 0.0, "SmoothPlastic", 0),
    "rug_bord": ("EBE3D1", 0.95, 0.0, "SmoothPlastic", 0),
    "rug_bord_dk": ("4A3B32", 0.95, 0.0, "SmoothPlastic", 0),
    # --- plants / soil
    "leaf": ("2F6E2C", 0.95, 0.0, "SmoothPlastic", 0),
    "leaf_dk": ("22522A", 0.95, 0.0, "SmoothPlastic", 0),
    "leaf_lt": ("679A42", 0.95, 0.0, "SmoothPlastic", 0),
    "leaf_hl": ("8DB050", 0.95, 0.0, "SmoothPlastic", 0),
    "bark": ("4A3326", 0.95, 0.0, "SmoothPlastic", 0),
    "soil": ("4A3A2C", 0.95, 0.0, "Ground", 0),
    # --- misc
    "cardboard": ("B58B5A", 0.9, 0.0, "SmoothPlastic", 0),
    "rubber": ("1A1A1C", 0.9, 0.0, "SmoothPlastic", 0),
})

# slab-only swatches: the only ones allowed a textured Roblox material
PALETTE.update({
    "concrete": ("B9B5AD", 0.9, 0.0, "Concrete", 0),
    "concrete_dk": ("8E8A83", 0.9, 0.0, "Concrete", 0),
    "turf": ("5E8A3A", 0.95, 0.0, "Grass", 0),
    "mulch": ("5A3B26", 0.95, 0.0, "Ground", 0),
    "gravel": ("9C968C", 0.95, 0.0, "Pebble", 0),
    "asphalt": ("3A3B3D", 0.9, 0.0, "Asphalt", 0),
})

# bins (gen_bins, old house bin colours)
PALETTE.update({
    "bin_trash": ("3B4046", 0.5, 0.0, "SmoothPlastic", 0),
    "bin_trash_lid": ("2C3035", 0.5, 0.0, "SmoothPlastic", 0),
    "bin_rec": ("2F70C6", 0.5, 0.0, "SmoothPlastic", 0),
    "bin_rec_lid": ("F2C230", 0.5, 0.0, "SmoothPlastic", 0),
})

# Roblox Reflectance per swatch (default 0): keeps metals reading as metal on SmoothPlastic
REFLECTANCE = {
    "steel": 0.12,
    "steel_dk": 0.08,
    "chrome": 0.3,
    "brass": 0.15,
    "blk_metal": 0.05,
    "quartz": 0.04,
    "granite_dk": 0.06,
    "porcelain": 0.03,
    "appliance": 0.03,
}

# landscape (gen_landscape)
PALETTE.update({
    "stone_grey": ("A8A59E", 0.6, 0.0, "SmoothPlastic", 0),
    "edging_stone": ("A39A8E", 0.6, 0.0, "SmoothPlastic", 0),
    "board": ("8C6A47", 0.6, 0.0, "SmoothPlastic", 0),
    "board_dk": ("6E5236", 0.6, 0.0, "SmoothPlastic", 0),
})

# outbuildings (gen_outbuildings)
PALETTE.update({
    "shed_blue": ("94A8B8", 0.5, 0.0, "SmoothPlastic", 0),
    "shingle": ("4B4E54", 0.85, 0.0, "SmoothPlastic", 0),
    "shingle_br": ("5E4B3C", 0.85, 0.0, "SmoothPlastic", 0),
})

# fence (gen_fence, old fence colours)
PALETTE.update({
    "fence_a": ("A8774C", 0.55, 0.0, "SmoothPlastic", 0),
    "fence_b": ("9A6C44", 0.55, 0.0, "SmoothPlastic", 0),
    "fence_post": ("8A6140", 0.55, 0.0, "SmoothPlastic", 0),
})

# frames (gen_frames)
PALETTE.update({
    "art_lav": ("A99BC4", 0.85, 0.0, "SmoothPlastic", 0),
})

# street (gen_street)
PALETTE.update({
    "line_w": ("ECECE4", 0.6, 0.0, "SmoothPlastic", 0),
    "line_y": ("F0C02E", 0.6, 0.0, "SmoothPlastic", 0),
    "hydrant": ("D6352D", 0.45, 0.1, "SmoothPlastic", 0),
    "hydrant_cap": ("E9E3D6", 0.45, 0.1, "SmoothPlastic", 0),
    "mail_flag": ("D23A2E", 0.5, 0.0, "SmoothPlastic", 0),
})

# house shell kit (kit_*): colours from the Suburban House shell (reference/suburban-house/HouseShell.py PAL)
PALETTE.update({
    "siding": ("B8C4B0", 0.6, 0.0, "SmoothPlastic", 0),
    "siding_sh": ("7F8C79", 0.6, 0.0, "SmoothPlastic", 0),     # lap butt edge / shadow line
    "siding_w": ("EDEBE4", 0.6, 0.0, "SmoothPlastic", 0),      # warm white siding variant
    "wall_core": ("9AA694", 0.8, 0.0, "SmoothPlastic", 0),     # hidden structure
    "plaster": ("F1ECE2", 0.8, 0.0, "SmoothPlastic", 0),       # interior walls (recolour per room in Studio)
    "drywall": ("E6E2DA", 0.8, 0.0, "SmoothPlastic", 0),       # garage walls
    "ceiling": ("FAFAF7", 0.8, 0.0, "SmoothPlastic", 0),
    "trim": ("F7F7F4", 0.5, 0.0, "SmoothPlastic", 0),          # trim, casings, baseboards, frames
    "brick": ("8E4B3A", 0.85, 0.0, "SmoothPlastic", 0),        # brick built as geometry, not texture
    "mortar": ("B8B2A6", 0.9, 0.0, "SmoothPlastic", 0),
    "floor_wood": ("A8743F", 0.55, 0.0, "SmoothPlastic", 0),
    "floor_wood_dk": ("94653A", 0.55, 0.0, "SmoothPlastic", 0),
    "tile": ("D8D9D4", 0.35, 0.0, "SmoothPlastic", 0),
    "tile_bath": ("E3E7EA", 0.35, 0.0, "SmoothPlastic", 0),
    "grout": ("A9AAA6", 0.8, 0.0, "SmoothPlastic", 0),
    "slate_tile": ("59606B", 0.5, 0.0, "SmoothPlastic", 0),
    "carpet": ("CBBFAD", 0.95, 0.0, "SmoothPlastic", 0),
    "stair_tread": ("8A6A4E", 0.55, 0.0, "SmoothPlastic", 0),
    "roof": ("4B4E54", 0.85, 0.0, "SmoothPlastic", 0),
    "ridge": ("393C41", 0.85, 0.0, "SmoothPlastic", 0),
    "soffit": ("EEEEEA", 0.7, 0.0, "SmoothPlastic", 0),
    "frosted": ("E2ECF1", 0.2, 0.0, "Glass", 0.25),
    "shutter": ("1E2023", 0.5, 0.0, "SmoothPlastic", 0),
    "door_navy": ("1D2C4C", 0.4, 0.0, "SmoothPlastic", 0),
    "door_int": ("F3F2EE", 0.45, 0.0, "SmoothPlastic", 0),
    "gutter": ("F2F2EF", 0.45, 0.0, "SmoothPlastic", 0),
    "gutter_in": ("9A9C9E", 0.6, 0.0, "SmoothPlastic", 0),
    "deck": ("8A6B52", 0.6, 0.0, "SmoothPlastic", 0),
    "garage_door": ("EFEFEA", 0.45, 0.0, "SmoothPlastic", 0),
    "garage_seam": ("BDBDB7", 0.6, 0.0, "SmoothPlastic", 0),
    "rail": ("6B4A33", 0.55, 0.0, "SmoothPlastic", 0),
})

# play / patio (gen_play_patio)
PALETTE.update({
    "swing_blue": ("3F7DB8", 0.45, 0.3, "SmoothPlastic", 0),
    "canopy_teal": ("2E9C94", 0.9, 0.0, "SmoothPlastic", 0),
})

# clutter (gen_clutter; c_* are old house colours)
PALETTE.update({
    "c_red": ("B04A3E", 0.5, 0.0, "SmoothPlastic", 0),
    "c_blue": ("3E5F8A", 0.5, 0.0, "SmoothPlastic", 0),
    "c_green": ("5B7A4D", 0.5, 0.0, "SmoothPlastic", 0),
    "c_yellow": ("D9AE48", 0.5, 0.0, "SmoothPlastic", 0),
    "c_cream": ("E6DCC2", 0.5, 0.0, "SmoothPlastic", 0),
    "tub_blue": ("3E6FA6", 0.5, 0.0, "SmoothPlastic", 0),
    "orange": ("E08A2E", 0.5, 0.0, "SmoothPlastic", 0),
    "wicker": ("B28F5E", 0.8, 0.0, "SmoothPlastic", 0),
    "cardboard_dk": ("957048", 0.9, 0.0, "SmoothPlastic", 0),
    "hose_green": ("4F8A4A", 0.6, 0.0, "SmoothPlastic", 0),
})

# shrubs and garden plants (gen_shrubs)
PALETTE.update({
    "leaf_sh": ("21482A", 0.95, 0.0, "SmoothPlastic", 0),
    "fl_red": ("D93F4A", 0.8, 0.0, "SmoothPlastic", 0),
    "fl_yel": ("F3C93A", 0.8, 0.0, "SmoothPlastic", 0),
    "fl_pur": ("8C5FCB", 0.8, 0.0, "SmoothPlastic", 0),
    "fl_pur_dk": ("6A45A6", 0.85, 0.0, "SmoothPlastic", 0),
    "fl_wht": ("F5F1E8", 0.8, 0.0, "SmoothPlastic", 0),
    "fl_org": ("EE8A36", 0.8, 0.0, "SmoothPlastic", 0),
    "fl_eye": ("5B3A1F", 0.85, 0.0, "SmoothPlastic", 0),
    "hyd_blue": ("86A6DE", 0.8, 0.0, "SmoothPlastic", 0),
    "hyd_blue_dk": ("5F79BC", 0.85, 0.0, "SmoothPlastic", 0),
    "hyd_pink": ("EBA3C4", 0.8, 0.0, "SmoothPlastic", 0),
    "hyd_pink_dk": ("C9789F", 0.85, 0.0, "SmoothPlastic", 0),
    "grass_plume": ("D9C89C", 0.9, 0.0, "SmoothPlastic", 0),
    "tomato": ("D7402F", 0.45, 0.0, "SmoothPlastic", 0),
    "cabbage": ("A6CF6C", 0.8, 0.0, "SmoothPlastic", 0),
    "cabbage_dk": ("6F9A5E", 0.85, 0.0, "SmoothPlastic", 0),
    "twine": ("CDB68A", 0.9, 0.0, "SmoothPlastic", 0),
})

# weapons (misc/generators/gen_weapons)
PALETTE.update({
    "gun_blued": ("2A2C31", 0.35, 0.75, "SmoothPlastic", 0),   # blued / black-nitride steel
    "poly_olive": ("545A45", 0.7, 0.0, "SmoothPlastic", 0),    # synthetic stock, limbs
    "lens": ("1F3242", 0.05, 0.3, "Glass", 0.15),             # coated scope glass, blue-black
    "germanium": ("4A4652", 0.15, 0.7, "SmoothPlastic", 0),    # thermal objective lens
})
REFLECTANCE.update({"gun_blued": 0.06, "germanium": 0.12})

# post office (gen_post_*, kit_post): generic plain blue / red / white, no real postal service colours or logos
PALETTE.update({
    "post_blue": ("2B4C7E", 0.45, 0.1, "SmoothPlastic", 0),     # collection boxes, signs, trims, flag canton
    "post_blue_dk": ("1F3557", 0.45, 0.1, "SmoothPlastic", 0),  # box legs / bases, shadows of blue parts
    "post_red": ("B8322F", 0.5, 0.0, "SmoothPlastic", 0),       # stripes, flags, accent bands
    "post_white": ("F2F1EC", 0.4, 0.0, "SmoothPlastic", 0),     # vehicle bodies, flag stripes, signs
    "paper_w": ("F3F0E8", 0.85, 0.0, "SmoothPlastic", 0),       # same as gen_bath paper towel; envelopes, forms, labels, letters
    "kraft": ("A88355", 0.9, 0.0, "SmoothPlastic", 0),          # kraft envelopes, brown wrapping paper
    "manila": ("D9C08A", 0.85, 0.0, "SmoothPlastic", 0),        # large flat envelopes, tags
    "mailer_y": ("E3CF8E", 0.7, 0.0, "SmoothPlastic", 0),       # padded / bubble mailers
    "canvas": ("C9BC9E", 0.9, 0.0, "SmoothPlastic", 0),         # mail sacks, hampers
    "canvas_dk": ("8C7F65", 0.9, 0.0, "SmoothPlastic", 0),      # sack seams, hamper trim, straps
    "rubber_band": ("B5603E", 0.7, 0.0, "SmoothPlastic", 0),
    "limestone": ("D4CCBB", 0.7, 0.0, "SmoothPlastic", 0),      # stone base course, sills, surrounds, coping
    "granite_lt": ("A7A39C", 0.5, 0.0, "SmoothPlastic", 0),     # front steps, cornerstone
    "terrazzo": ("D9D2C4", 0.3, 0.0, "SmoothPlastic", 0),       # lobby floor field
    "terrazzo_bd": ("6E5E4F", 0.3, 0.0, "SmoothPlastic", 0),    # lobby floor border / divider strips
    "lino": ("B9B3A2", 0.5, 0.0, "SmoothPlastic", 0),           # workroom floor
    "laminate_post": ("C7C2B6", 0.45, 0.0, "SmoothPlastic", 0), # service counter front / tops
})
REFLECTANCE.update({"post_blue": 0.04, "terrazzo": 0.05})

_unknown = sorted(set(REFLECTANCE) - set(PALETTE))
if _unknown:
    raise KeyError(f"REFLECTANCE names unknown swatches: {', '.join(_unknown)}")

# coffee shop (kit_cafe, gen_cafe_counter, gen_cafe_kitchen)
PALETTE.update({
    "caf_green": ("2F4A3C", 0.45, 0.0, "SmoothPlastic", 0),     # shopfront paint, sign band, counter fronts
    "caf_cream": ("EFE6D2", 0.5, 0.0, "SmoothPlastic", 0),      # sign letters, mugs, trim
    "caf_plaster": ("E9DEC6", 0.85, 0.0, "SmoothPlastic", 0),   # warm cafe walls
    "caf_back": ("D5DBD6", 0.8, 0.0, "SmoothPlastic", 0),       # washable paint in the back rooms
    "caf_brick": ("96513D", 0.85, 0.0, "SmoothPlastic", 0),
    "caf_brick_lt": ("A9654C", 0.85, 0.0, "SmoothPlastic", 0),
    "caf_chalk": ("262B29", 0.9, 0.0, "SmoothPlastic", 0),      # chalkboards
    "caf_chalk_w": ("E9E6DC", 0.9, 0.0, "SmoothPlastic", 0),    # chalk lettering
    "caf_bean": ("4E2F1C", 0.5, 0.0, "SmoothPlastic", 0),
    "caf_burlap": ("B59668", 0.95, 0.0, "SmoothPlastic", 0),
    "caf_pastry": ("D29347", 0.6, 0.0, "SmoothPlastic", 0),
    "caf_pastry_dk": ("7E4A24", 0.6, 0.0, "SmoothPlastic", 0),
    "caf_icing": ("EFB9C0", 0.5, 0.0, "SmoothPlastic", 0),
    "caf_red": ("A6342C", 0.4, 0.1, "SmoothPlastic", 0),        # espresso machine panels
    "caf_quarry": ("8C4A37", 0.6, 0.0, "SmoothPlastic", 0),
})

# Suburban House fill (gen_suburban_fill)
PALETTE.update({
    "sf_denim": ("3F5573", 0.9, 0.0, "SmoothPlastic", 0),
    "sf_blush": ("C98F86", 0.9, 0.0, "SmoothPlastic", 0),
    "sf_charcoal": ("3A3D42", 0.9, 0.0, "SmoothPlastic", 0),
    "sf_pasta": ("DDB765", 0.8, 0.0, "SmoothPlastic", 0),
    "sf_bean": ("7A3B2A", 0.8, 0.0, "SmoothPlastic", 0),
    "sf_oil": ("C9A02C", 0.3, 0.0, "SmoothPlastic", 0),
})

# ocean pack (kit_yacht, gen_yacht_*, kit_lighthouse, gen_lighthouse_props, kit_condo, gen_condo_props)
PALETTE.update({
    "sea_hull_w": ("F3F4F2", 0.3, 0.0, "SmoothPlastic", 0),     # gelcoat: hull, superstructure
    "sea_navy": ("1F3A57", 0.35, 0.0, "SmoothPlastic", 0),      # boot stripe, canvas trim
    "sea_bottom": ("7A2E2A", 0.6, 0.0, "SmoothPlastic", 0),     # antifoul below the waterline
    "sea_teak_deck": ("B7895A", 0.6, 0.0, "SmoothPlastic", 0),  # laid teak planks
    "sea_caulk": ("3A332D", 0.8, 0.0, "SmoothPlastic", 0),      # black deck seams
    "sea_canvas": ("E9E3D2", 0.9, 0.0, "SmoothPlastic", 0),     # outdoor cushions
    "sea_tint": ("5E7C8C", 0.05, 0.2, "Glass", 0.35),           # tinted marine / balcony glazing
    "sea_float": ("5B646C", 0.8, 0.0, "SmoothPlastic", 0),      # floaty tubes and deck pads
    "sea_white_tower": ("ECE7DB", 0.85, 0.0, "SmoothPlastic", 0),  # limewashed lighthouse masonry
    "sea_red": ("A93A30", 0.6, 0.0, "SmoothPlastic", 0),        # lighthouse band, dome
    "sea_stone": ("8B867C", 0.9, 0.0, "SmoothPlastic", 0),      # tower stone, stair treads
    "sea_iron": ("2E3336", 0.55, 0.5, "SmoothPlastic", 0),      # cast iron stairs, gallery, drums
    "sea_rock": ("5A5A57", 0.95, 0.0, "Slate", 0),              # outside rock only
    "sea_sand": ("D8C7A4", 0.9, 0.0, "SmoothPlastic", 0),       # condo stucco / accents
    "sea_aqua": ("6FA8A6", 0.7, 0.0, "SmoothPlastic", 0),       # condo coastal accent
    "sea_lens": ("BFE3D8", 0.03, 0.1, "Glass", 0.45),           # fresnel prisms
})
