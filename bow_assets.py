from pathlib import Path
import numpy as np
from PIL import Image

from bow_solver import (
    fbm_2d, height_to_normal_dx, save_pbr_triplet, dist_to_segment,
)

def render_arrow_layer(
    xx: np.ndarray, yy: np.ndarray,
    tail_x: float, tail_y: float, tip_x: float, tip_y: float,
    jitter_seed: int = 101, jitter_amp: float = 0.0045
) -> dict:
    wobble = (fbm_2d(xx * 22.0, yy * 22.0, octaves=3, seed=jitter_seed) - 0.5) * jitter_amp
    px, py = xx + wobble, yy - wobble

    dx_v, dy_v = tip_x - tail_x, tip_y - tail_y
    v_len = max(float(np.hypot(dx_v, dy_v)), 1e-6)
    ux_v, uy_v = dx_v / v_len, dy_v / v_len
    nx_v, ny_v = -uy_v, ux_v

    rel_x, rel_y = px - tail_x, py - tail_y
    along = (rel_x * ux_v + rel_y * uy_v) / v_len
    perp = rel_x * nx_v + rel_y * ny_v

    r_shaft = 0.022
    in_shaft = (along >= 0.08) & (along <= 0.84) & (np.abs(perp) <= r_shaft)
    shaft_cyl = np.sqrt(np.clip(1.0 - (perp / r_shaft) ** 2, 0.0, 1.0))
    grain = fbm_2d(along * 36.0, perp * 120.0, octaves=4, seed=jitter_seed + 11)
    wood_rgb = np.array([0.52, 0.35, 0.19], np.float32) * (0.76 + 0.42 * grain[..., None]) * (0.65 + 0.45 * shaft_cyl[..., None])

    tip_t = (along - 0.78) / 0.23
    tip_half_w = np.where(tip_t < 0.32, tip_t / 0.32 * 0.072, np.clip((1.0 - tip_t) / 0.68, 0.0, 1.0) * 0.072)
    in_tip = (tip_t >= 0.0) & (tip_t <= 1.0) & (np.abs(perp) <= tip_half_w)
    tip_ridge = np.clip(1.0 - np.abs(perp) / np.maximum(tip_half_w, 1e-4), 0.0, 1.0)
    steel_n = fbm_2d(px * 40.0, py * 40.0, octaves=3, seed=jitter_seed + 29)
    tip_rgb = np.array([0.70, 0.75, 0.82], np.float32) * (0.62 + 0.52 * tip_ridge[..., None]) * (0.88 + 0.22 * steel_n[..., None])
    edge_glint = (tip_t > 0.15) & (np.abs(perp) > tip_half_w * 0.68) & in_tip

    fletch_t = (along - 0.01) / 0.23
    fletch_w = 0.024 + 0.052 * np.power(np.maximum(np.sin(np.clip(fletch_t, 0.0, 1.0) * np.pi), 0.0), 0.75)
    in_fletch = (fletch_t >= 0.0) & (fletch_t <= 1.0) & (np.abs(perp) <= fletch_w) & (~in_shaft)
    barbs = 0.5 + 0.5 * np.sin(along * 125.0 - np.abs(perp) * 190.0)
    feather_base = np.where(
        (fletch_t < 0.28)[..., None],
        np.array([0.78, 0.22, 0.18], np.float32),
        np.array([0.91, 0.93, 0.96], np.float32)
    )
    fletch_rgb = feather_base * (0.78 + 0.26 * barbs[..., None])
    in_nock = (along >= 0.04) & (along < 0.10) & (np.abs(perp) <= 0.026)

    mask = in_fletch | in_shaft | in_nock | in_tip
    rgb = np.zeros((*xx.shape, 3), dtype=np.float32)
    rgb = np.where(in_fletch[..., None], fletch_rgb, rgb)
    rgb = np.where(in_shaft[..., None], wood_rgb, rgb)
    rgb = np.where(in_nock[..., None], np.array([0.82, 0.64, 0.26], np.float32), rgb)
    rgb = np.where(in_tip[..., None], tip_rgb, rgb)

    height = np.zeros_like(xx, dtype=np.float32)
    height = np.where(in_fletch, 0.28 + barbs * 0.12, height)
    height = np.where(in_shaft, 0.45 + shaft_cyl * 0.35, height)
    height = np.where(in_nock, 0.82, height)
    height = np.where(in_tip, 0.52 + tip_ridge * 0.46, height)

    metal = np.where(in_tip | in_nock, 235, 0).astype(np.uint8)
    rough = np.where(in_tip, 52, np.where(in_nock, 68, np.where(in_shaft, 165, 210))).astype(np.uint8)
    emissive = np.where(edge_glint, 38, 0).astype(np.uint8)

    return {"mask": mask, "rgb": rgb, "height": height, "metal": metal, "emissive": emissive, "rough": rough}

def build_bow_states(items_dir: Path, res: int = 128):
    ux = np.linspace(0.0, 1.0, res, endpoint=False, dtype=np.float32)
    vy = np.linspace(0.0, 1.0, res, endpoint=False, dtype=np.float32)
    yy, xx = np.meshgrid(vy, ux, indexing="ij")

    states = [
        ("bow_standby",   0.00, 151),
        ("bow_pulling_0", 0.34, 173),
        ("bow_pulling_1", 0.68, 197),
        ("bow_pulling_2", 1.00, 229),
    ]

    for stem, pull, seed in states:
        n_steps = 110
        s_vals = np.linspace(-1.0, 1.0, n_steps, dtype=np.float32)
        span = 0.36 - 0.045 * pull
        arch = 0.23 + 0.055 * pull
        recurve = 0.042 * (s_vals ** 5)

        mid_x, mid_y = 0.42 - 0.03 * pull, 0.42 - 0.03 * pull
        curve_offset = arch * (1.0 - s_vals ** 2) - recurve
        pts_x = mid_x + s_vals * span - curve_offset * 0.707
        pts_y = mid_y - s_vals * span - curve_offset * 0.707

        limb_jit = (fbm_2d(xx * 18.0, yy * 18.0, octaves=3, seed=seed) - 0.5) * 0.0055
        qx, qy = xx + limb_jit, yy - limb_jit

        min_d = np.full_like(xx, 10.0, dtype=np.float32)
        best_s = np.zeros_like(xx, dtype=np.float32)
        for i in range(n_steps - 1):
            d_seg, t_seg = dist_to_segment(qx, qy, float(pts_x[i]), float(pts_y[i]), float(pts_x[i + 1]), float(pts_y[i + 1]))
            s_here = s_vals[i] + t_seg * (s_vals[i + 1] - s_vals[i])
            better = d_seg < min_d
            min_d = np.where(better, d_seg, min_d)
            best_s = np.where(better, s_here, best_s)

        abs_s = np.abs(best_s)
        limb_r = 0.040 * (1.0 - 0.42 * (abs_s ** 1.4)) + 0.012 * np.exp(-((abs_s / 0.20) ** 2))
        in_limb = min_d <= limb_r
        limb_cyl = np.sqrt(np.clip(1.0 - (min_d / np.maximum(limb_r, 1e-4)) ** 2, 0.0, 1.0))

        wood_grain = fbm_2d(best_s * 24.0 + 4.0, (min_d / np.maximum(limb_r, 1e-4)) * 12.0, octaves=4, seed=seed + 7)
        in_grip = in_limb & (abs_s < 0.19)
        in_gold_collar = in_limb & (((abs_s >= 0.19) & (abs_s < 0.24)) | ((abs_s >= 0.84) & (abs_s < 0.89)))
        in_horn_tip = in_limb & (abs_s >= 0.89)

        limb_wood = np.array([0.46, 0.28, 0.14], np.float32) * (0.72 + 0.48 * wood_grain[..., None]) * (0.58 + 0.52 * limb_cyl[..., None])
        leather_wrap = 0.5 + 0.5 * np.sin(best_s * 165.0)
        grip_rgb = np.array([0.22, 0.15, 0.11], np.float32) * (0.75 + 0.35 * leather_wrap[..., None]) * (0.65 + 0.45 * limb_cyl[..., None])
        collar_rgb = np.array([0.85, 0.68, 0.29], np.float32) * (0.70 + 0.45 * limb_cyl[..., None])
        tip_rgb = np.array([0.24, 0.26, 0.30], np.float32) * (0.72 + 0.42 * limb_cyl[..., None])

        tip_bl_x, tip_bl_y = float(pts_x[2]), float(pts_y[2])
        tip_tr_x, tip_tr_y = float(pts_x[-3]), float(pts_y[-3])
        nock_pull_x = 0.5 * (tip_bl_x + tip_tr_x) + pull * 0.22
        nock_pull_y = 0.5 * (tip_bl_y + tip_tr_y) + pull * 0.22

        d_str1, t_str1 = dist_to_segment(xx, yy, tip_bl_x, tip_bl_y, nock_pull_x, nock_pull_y)
        d_str2, t_str2 = dist_to_segment(xx, yy, tip_tr_x, tip_tr_y, nock_pull_x, nock_pull_y)
        tremor1 = (0.0022 + 0.0045 * pull) * np.sin(t_str1 * np.pi) * np.sin(t_str1 * 26.0 + seed)
        tremor2 = (0.0022 + 0.0045 * pull) * np.sin(t_str2 * np.pi) * np.cos(t_str2 * 26.0 + seed)
        d_str = np.minimum(np.abs(d_str1 + tremor1), np.abs(d_str2 + tremor2))
        in_string = (d_str <= 0.0115) & (~in_limb)
        str_cyl = np.sqrt(np.clip(1.0 - (d_str / 0.0115) ** 2, 0.0, 1.0))
        string_rgb = np.array([0.84, 0.86, 0.89], np.float32) * (0.68 + 0.36 * str_cyl[..., None])

        mask = in_string | in_limb
        rgb = np.zeros((res, res, 3), dtype=np.float32)
        rgb = np.where(in_string[..., None], string_rgb, rgb)
        rgb = np.where(in_limb[..., None], limb_wood, rgb)
        rgb = np.where(in_grip[..., None], grip_rgb, rgb)
        rgb = np.where(in_gold_collar[..., None], collar_rgb, rgb)
        rgb = np.where(in_horn_tip[..., None], tip_rgb, rgb)

        height = np.zeros((res, res), dtype=np.float32)
        height = np.where(in_string, 0.32 + str_cyl * 0.25, height)
        height = np.where(in_limb, 0.42 + limb_cyl * 0.42 + wood_grain * 0.08, height)
        height = np.where(in_grip, 0.48 + limb_cyl * 0.44 + leather_wrap * 0.07, height)
        height = np.where(in_gold_collar, 0.56 + limb_cyl * 0.44, height)

        metal = np.where(in_gold_collar | in_horn_tip, 230, 0).astype(np.uint8)
        rough = np.where(in_gold_collar, 58, np.where(in_horn_tip, 76, np.where(in_grip, 195, 138))).astype(np.uint8)
        emissive = np.zeros((res, res), dtype=np.uint8)

        if pull > 0.0:
            al = render_arrow_layer(xx, yy, nock_pull_x, nock_pull_y, nock_pull_x - 0.54, nock_pull_y - 0.54, jitter_seed=seed + 41, jitter_amp=0.0038)
            am = al["mask"]
            mask = mask | am
            rgb = np.where(am[..., None], al["rgb"], rgb)
            height = np.where(am, al["height"] + 0.12, height)
            metal = np.where(am, al["metal"], metal)
            rough = np.where(am, al["rough"], rough)
            emissive = np.where(am, np.maximum(emissive, int(18 + 36 * pull)), emissive).astype(np.uint8)

        rgba = np.concatenate([
            np.clip(np.rint(np.clip(rgb, 0.0, 1.0) * 255.0), 0, 255).astype(np.uint8),
            np.where(mask, 255, 0).astype(np.uint8)[..., None],
        ], axis=-1)
        norm = height_to_normal_dx(height, strength=4.0)
        mer = np.stack([metal, emissive, rough, np.full((res, res), 255, dtype=np.uint8)], axis=-1)
        save_pbr_triplet(items_dir, stem, rgba, norm, mer)

def build_arrow_item_and_entity(pack_root: Path, res: int = 128):
    ux = np.linspace(0.0, 1.0, res, endpoint=False, dtype=np.float32)
    vy = np.linspace(0.0, 1.0, res, endpoint=False, dtype=np.float32)
    yy, xx = np.meshgrid(vy, ux, indexing="ij")

    al = render_arrow_layer(xx, yy, 0.14, 0.86, 0.88, 0.12, jitter_seed=307, jitter_amp=0.0045)
    rgba = np.concatenate([
        np.clip(np.rint(np.clip(al["rgb"], 0.0, 1.0) * 255.0), 0, 255).astype(np.uint8),
        np.where(al["mask"], 255, 0).astype(np.uint8)[..., None],
    ], axis=-1)
    norm = height_to_normal_dx(al["height"], strength=4.0)
    mer = np.stack([al["metal"], al["emissive"], al["rough"], np.full((res, res), 255, dtype=np.uint8)], axis=-1)
    save_pbr_triplet(pack_root / "textures" / "items", "arrow", rgba, norm, mer)

    ew, eh, scale = 128, 128, 4
    ent_rgb = np.zeros((eh, ew, 3), dtype=np.float32)
    ent_a = np.zeros((eh, ew), dtype=np.uint8)
    ent_h = np.zeros((eh, ew), dtype=np.float32)
    ent_m = np.zeros((eh, ew), dtype=np.uint8)
    ent_r = np.full((eh, ew), 185, dtype=np.uint8)

    ey, ex = np.meshgrid(np.arange(eh, dtype=np.float32) / eh, np.arange(ew, dtype=np.float32) / ew, indexing="ij")
    w_noise = fbm_2d(ex * 28.0, ey * 28.0, octaves=4, seed=409)

    for row_off in [0, 10]:
        y0, y1 = row_off * scale, (row_off + 5) * scale
        x0, x1 = 0, 16 * scale
        sub_y = np.linspace(-1.0, 1.0, y1 - y0, dtype=np.float32)[:, None]
        sub_x = np.linspace(0.0, 1.0, x1 - x0, dtype=np.float32)[None, :]

        tip_env = np.where(sub_x < 0.28, (sub_x / 0.28) * 0.95 + 0.12, 0.0)
        in_p_tip = (sub_x < 0.28) & (np.abs(sub_y) <= tip_env)
        in_p_shaft = (sub_x >= 0.18) & (sub_x <= 0.92) & (np.abs(sub_y) <= 0.24)
        fletch_env = 0.26 + 0.72 * np.power(np.maximum(np.sin(np.clip((sub_x - 0.66) / 0.34, 0.0, 1.0) * np.pi), 0.0), 0.7)
        in_p_fletch = (sub_x >= 0.66) & (np.abs(sub_y) <= fletch_env) & (~in_p_shaft)

        p_mask = in_p_tip | in_p_shaft | in_p_fletch
        wn = w_noise[y0:y1, x0:x1]
        barbs = 0.5 + 0.5 * np.sin(sub_x * 90.0 - np.abs(sub_y) * 32.0)

        c_block = np.zeros((y1 - y0, x1 - x0, 3), dtype=np.float32)
        c_block = np.where(in_p_fletch[..., None], np.array([0.90, 0.92, 0.96], np.float32) * (0.78 + 0.25 * barbs[..., None]), c_block)
        c_block = np.where((in_p_fletch & (sub_x > 0.88))[..., None], np.array([0.78, 0.22, 0.18], np.float32), c_block)
        c_block = np.where(in_p_shaft[..., None], np.array([0.50, 0.34, 0.18], np.float32) * (0.78 + 0.38 * wn[..., None]), c_block)
        c_block = np.where(in_p_tip[..., None], np.array([0.72, 0.77, 0.84], np.float32) * (0.72 + 0.35 * (1.0 - np.abs(sub_y))[..., None]), c_block)

        ent_rgb[y0:y1, x0:x1] = c_block
        ent_a[y0:y1, x0:x1] = np.where(p_mask, 255, 0).astype(np.uint8)
        ent_h[y0:y1, x0:x1] = np.where(in_p_tip, 0.85, np.where(in_p_shaft, 0.65, np.where(in_p_fletch, 0.38 + barbs * 0.12, 0.0)))
        ent_m[y0:y1, x0:x1] = np.where(in_p_tip, 235, 0).astype(np.uint8)
        ent_r[y0:y1, x0:x1] = np.where(in_p_tip, 54, np.where(in_p_shaft, 165, 210)).astype(np.uint8)

        fy0, fy1 = (row_off + 5) * scale, (row_off + 10) * scale
        fx0, fx1 = 0, 5 * scale
        cy, cx = np.meshgrid(np.linspace(-1.0, 1.0, fy1 - fy0, dtype=np.float32), np.linspace(-1.0, 1.0, fx1 - fx0, dtype=np.float32), indexing="ij")
        cross_fin = (np.abs(cx) <= 0.24) | (np.abs(cy) <= 0.24)
        ent_rgb[fy0:fy1, fx0:fx1] = np.where(cross_fin[..., None], np.array([0.88, 0.90, 0.94], np.float32), 0.0)
        ent_a[fy0:fy1, fx0:fx1] = np.where(cross_fin, 255, 0).astype(np.uint8)
        ent_h[fy0:fy1, fx0:fx1] = np.where(cross_fin, 0.55, 0.0)

    ent_rgba = np.concatenate([np.clip(np.rint(ent_rgb * 255.0), 0, 255).astype(np.uint8), ent_a[..., None]], axis=-1)
    ent_norm = height_to_normal_dx(ent_h, strength=3.6)
    ent_mer = np.stack([ent_m, np.zeros((eh, ew), dtype=np.uint8), ent_r, np.full((eh, ew), 255, dtype=np.uint8)], axis=-1)
    save_pbr_triplet(pack_root / "textures" / "entity", "arrows", ent_rgba, ent_norm, ent_mer)

def build_pack_icon(pack_root: Path):
    drawn = Image.open(pack_root / "textures" / "items" / "bow_pulling_2.png").convert("RGBA")
    arr = np.array(drawn, dtype=np.float32) / 255.0
    res = arr.shape[0]
    yy, xx = np.meshgrid(np.linspace(-1.0, 1.0, res, dtype=np.float32), np.linspace(-1.0, 1.0, res, dtype=np.float32), indexing="ij")
    r = np.sqrt(xx * xx + yy * yy)

    bg = (
        np.array([0.07, 0.11, 0.19], np.float32) * (1.0 - np.clip(r * 0.65, 0.0, 0.75))[..., None]
        + np.array([0.16, 0.32, 0.56], np.float32) * np.exp(-(r ** 2) * 2.6)[..., None] * 0.55
    )
    border = ((np.abs(xx) > 0.92) | (np.abs(yy) > 0.92)) & ((np.abs(xx) < 0.97) & (np.abs(yy) < 0.97))
    bg = np.where(border[..., None], np.array([0.76, 0.60, 0.28], np.float32), bg)

    fg_rgb, fg_a = arr[..., :3], arr[..., 3:4]
    comp = bg * (1.0 - fg_a) + fg_rgb * fg_a
    u8 = np.concatenate([np.clip(np.rint(np.clip(comp, 0.0, 1.0) * 255.0), 0, 255).astype(np.uint8), np.full((res, res, 1), 255, dtype=np.uint8)], axis=-1)
    Image.fromarray(u8, mode="RGBA").save(pack_root / "pack_icon.png", format="PNG", compress_level=5)
