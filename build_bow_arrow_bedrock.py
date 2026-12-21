import uuid
import time
import shutil
import zipfile
from pathlib import Path

from bow_solver import write_json_nobom
from bow_assets import build_bow_states, build_arrow_item_and_entity, build_pack_icon

BASE_DIR = Path.cwd()
PACK_DIR = BASE_DIR / "Mifjpn-Bow-Arrow-Bedrock"
MCPACK_PATH = BASE_DIR / "Mifjpn-Bow-Arrow-Bedrock.mcpack"

def package_mcpack(src_dir: Path, mcpack_path: Path):
    if mcpack_path.exists():
        mcpack_path.unlink()
    with zipfile.ZipFile(mcpack_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for fp in sorted(src_dir.rglob("*")):
            if fp.is_file():
                zf.write(fp, fp.relative_to(src_dir).as_posix())

def main():
    t0 = time.perf_counter()
    if PACK_DIR.exists():
        shutil.rmtree(PACK_DIR)
    PACK_DIR.mkdir(parents=True, exist_ok=True)

    print("[1/3] Synthesizing 128x tension-perturbed bow states (standby + pulling_0..2) with 3D PBR (_normal/_mer)...")
    build_bow_states(PACK_DIR / "textures" / "items", res=128)

    print("[2/3] Synthesizing 128x forged broadhead arrow item, in-flight entity projectile & pack_icon.png (no pack.png)...")
    build_arrow_item_and_entity(PACK_DIR, res=128)
    build_pack_icon(PACK_DIR)

    print("[3/3] Writing Bedrock 26.3-exclusive manifest.json (min_engine_version: [1, 26, 3]) & packaging .mcpack...")
    write_json_nobom(PACK_DIR / "manifest.json", {
        "format_version": 2,
        "header": {
            "name": "Mifjpn Bow & Arrow PBR (26.3)",
            "description": "128x 3D-Relief PBR Recurve Bow, Tension-Tremor String & Forged Broadhead Arrows exclusively for Bedrock Edition 26.3",
            "uuid": str(uuid.uuid5(uuid.NAMESPACE_DNS, "mifjpn.bow.arrow.bedrock.26.3.header.v1")),
            "version": [1, 0, 0],
            "min_engine_version": [1, 26, 3]
        },
        "modules": [{
            "type": "resources",
            "uuid": str(uuid.uuid5(uuid.NAMESPACE_DNS, "mifjpn.bow.arrow.bedrock.26.3.module.v1")),
            "version": [1, 0, 0]
        }],
        "capabilities": ["pbr"]
    })

    package_mcpack(PACK_DIR, MCPACK_PATH)
    elapsed = time.perf_counter() - t0
    print(f"[OK] Built {PACK_DIR.name} in {elapsed:.2f}s -> {MCPACK_PATH.name} ({MCPACK_PATH.stat().st_size / 1024:.1f} KB)")

if __name__ == "__main__":
    main()
