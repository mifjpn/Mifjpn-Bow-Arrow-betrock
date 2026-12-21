# Mifjpn Bow & Arrow PBR — Bedrock Edition 26.3

![Bedrock](https://img.shields.io/badge/Bedrock_Edition-26.3_Only-0078D4?style=flat-square)
![Engine](https://img.shields.io/badge/min__engine__version-1.26.3-1f6feb?style=flat-square)
![Resolution](https://img.shields.io/badge/Resolution-128x128_PBR-d97706?style=flat-square)
![Pipeline](https://img.shields.io/badge/RenderDragon-Vibrant_Visuals_PBR-8957e5?style=flat-square)
![License](https://img.shields.io/badge/License-MIT-2ea043?style=flat-square)

Procedural **128x128 3D-Relief PBR Recurve Bow & Forged Broadhead Arrow Overlay (`Mifjpn-Bow-Arrow-Bedrock.mcpack`)** built exclusively for **Minecraft Bedrock Edition 26.3** (`min_engine_version: 1.26.3`, RenderDragon / Vibrant Visuals).

外部画像を使用せず、引き絞り張力に応じたリム曲率変位・弦の微振動揺らぎ（ストリング・トレマー）・立体曲率法線（`_normal`）・鍛造金属／発光マップ（`_mer`）・統合版標準アイコン（`pack_icon.png`）を `NumPy` + `Pillow` から自動合成する、統合版 **Minecraft Bedrock Edition 26.3 専用**の弓＆矢 PBR オーバーレイパック（MITライセンス）です。

---

## Key Features / 技術仕様

* **Dynamic Recurve Limb Flex & Tension-Tremor Perturbation (`bow_standby`, `bow_pulling_0..2`)**
  * Progressive 4-stage parametric recurve bending with organic hand-carved limb micro-jitter and draw-proportional string tremor perturbation.
* **Forged Broadhead Arrow Item & 3D In-Flight Projectile (`items/arrow`, `entity/arrows`)**
  * Sculpted diamond-bevel steel broadhead, brass nock collar, wood-grain cylindrical shaft, and barbed crimson/white feather fletching across both inventory and in-flight 3D entities.
* **RenderDragon 3D-Relief PBR (`_normal` + `_mer` + `.texture_set.json`)**
  * DirectX (`-Y`) cylindrical & bevel relief normals paired with metallic gold collars (`M=230`), forged steel broadheads (`M=235`), and subtle draw-charge edge glint.
* **Native Bedrock `pack_icon.png` & 26.3 Engine Lock**
  * Legacy Java `pack.png` replaced with native 128x128 `pack_icon.png` and locked strictly to `min_engine_version: [1, 26, 3]`.

---

## Architecture / モジュール構成

| Path | Description |
| :--- | :--- |
| **`Mifjpn-Bow-Arrow-Bedrock.mcpack`** | Compiled Bedrock 26.3 128x 3D-relief bow & arrow PBR overlay |
| `Mifjpn-Bow-Arrow-Bedrock/` | Unpacked textures, `.texture_set.json`, entity projectile PBR & `pack_icon.png` |
| `bow_solver.py` | Noise perturbation, segment SDF & DirectX (`-Y`) normal/MER serializer |
| `bow_assets.py` | Parametric recurve bow flex, tension-tremor string, forged arrow item/entity & `pack_icon.png` generator |
| `build_bow_arrow_bedrock.py` | Bedrock 26.3 (`[1, 26, 3]`) manifest & `.mcpack` packager |

---

## Installation & Load Order / 導入と推奨ロード順

Import `Mifjpn-Bow-Arrow-Bedrock.mcpack` into **Minecraft Bedrock Edition 26.3** and place it **above** your base texture pack in **Active Resource Packs**:
（`.mcpack` を開くと、統合版 26.3 へのインポートができます。リソースパック画面でベーステクスチャより**上**に配置してください）

1. **[`Mifjpn-PT-Clouds-Refurbish-Bedrock-Shader.mcpack`](https://github.com/mifjpn/mifjpn-pt-clouds-refurbish-addon)** *(or Clouds / Standard PT shader)*
2. **`Mifjpn-Bow-Arrow-Bedrock.mcpack`** — *128x 3D-relief bow & arrow PBR overlay (26.3)*
3. **[`Mifjpn-Fire3D-Bedrock.mcpack`](https://github.com/mifjpn/Mifjpn-Fire3D-bedrock)** *(3D-relief fire & campfire PBR overlay)*
4. **[`Mifjpn-x128-FastLeaves.mcpack`](https://github.com/mifjpn/Mifjpn-x128-bedrock-texture)** *(Optional opaque foliage overlay)*
5. **[`Mifjpn-x128-Texture.mcpack`](https://github.com/mifjpn/Mifjpn-x128-bedrock-texture)** *(Base 128x128 PBR material pack)*

---

## License

MIT License
