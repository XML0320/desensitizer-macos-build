# -*- coding: utf-8 -*-
"""生成实心盾牌+锁形图标：多尺寸 PNG、Windows ICO、macOS ICNS。

纯 Pillow 实现，可在 Windows / macOS / Linux 上运行，无需系统图标工具。
运行：python tools/make_icon.py
"""
from __future__ import annotations

import os
import math

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "resources", "icons")
os.makedirs(OUT, exist_ok=True)

S = 1024          # 基准画布
SS = 4            # 超采样倍数，抗锯齿
C1 = (59, 130, 246)    # #3B82F6 蓝
C2 = (139, 92, 246)    # #8B5CF6 紫


def shield_points(scale: int):
    """盾牌轮廓点（经典圆角盾牌，顶部平、底部收尖）。"""
    w = S * scale
    # 归一化坐标
    pts_norm = [
        (0.20, 0.13), (0.80, 0.13),          # 顶边
        (0.86, 0.18), (0.86, 0.52),          # 右上 + 右侧
        (0.80, 0.72), (0.63, 0.87),          # 右下收
        (0.50, 0.93),                         # 底尖
        (0.37, 0.87), (0.20, 0.72),          # 左下收
        (0.14, 0.52), (0.14, 0.18),          # 左侧 + 左上
    ]
    return [(int(x * w), int(y * w)) for x, y in pts_norm]


def gradient(size: int) -> Image.Image:
    """对角蓝紫渐变。"""
    img = Image.new("RGB", (size, size))
    px = img.load()
    for y in range(size):
        for x in range(size):
            t = (x + y) / (2.0 * size)
            r = int(C1[0] + (C2[0] - C1[0]) * t)
            g = int(C1[1] + (C2[1] - C1[1]) * t)
            b = int(C1[2] + (C2[2] - C1[2]) * t)
            px[x, y] = (r, g, b)
    return img


def draw_lock(draw: ImageDraw.ImageDraw, scale: int):
    """在盾牌中央绘制白色锁形（锁体 + 锁梁 + 钥匙孔）。"""
    w = S * scale
    cx, cy = w * 0.50, w * 0.45
    body_w, body_h = w * 0.30, w * 0.245
    body_top = w * 0.44

    white = (255, 255, 255, 245)
    shadow = (23, 22, 84, 90)

    # 锁梁（半圆环）
    shackle_r = w * 0.115
    shackle_w = int(w * 0.052)
    box = (
        int(cx - shackle_r), int(cy - shackle_r * 1.05 - body_h * 0.45),
        int(cx + shackle_r), int(cy + shackle_r * 0.95 - body_h * 0.45),
    )
    draw.arc(box, start=180, end=360, fill=white, width=shackle_w)

    # 锁体（圆角矩形，带轻微阴影）
    pad = int(w * 0.009)
    body = (
        int(cx - body_w / 2), int(body_top),
        int(cx + body_w / 2), int(body_top + body_h),
    )
    r = int(w * 0.035)
    draw.rounded_rectangle(
        (body[0] + pad, body[1] + pad, body[2] + pad, body[3] + pad),
        radius=r, fill=shadow,
    )
    draw.rounded_rectangle(body, radius=r, fill=white)

    # 钥匙孔（紫色菱形/圆孔）
    hole_r = int(w * 0.035)
    hole_cy = int(body_top + body_h * 0.42)
    draw.ellipse(
        (int(cx - hole_r), int(hole_cy - hole_r), int(cx + hole_r), int(hole_cy + hole_r)),
        fill=C2 + (255,),
    )
    # 钥匙孔下方的梯形槽
    tw = hole_r * 0.62
    draw.polygon(
        [
            (int(cx - tw), int(hole_cy + hole_r * 0.4)),
            (int(cx + tw), int(hole_cy + hole_r * 0.4)),
            (int(cx + tw * 1.5), int(body_top + body_h * 0.78)),
            (int(cx - tw * 1.5), int(body_top + body_h * 0.78)),
        ],
        fill=C2 + (255,),
    )


def build_base() -> Image.Image:
    """绘制高分辨率底图（RGBA，透明背景）。"""
    size = S * SS
    # 盾牌蒙版
    mask = Image.new("L", (size, size), 0)
    md = ImageDraw.Draw(mask)
    md.polygon(shield_points(SS), fill=255)
    # 柔化边缘
    from PIL import ImageFilter
    mask = mask.filter(ImageFilter.GaussianBlur(radius=2 * SS))

    # 渐变作为盾牌填充
    grad = gradient(size).convert("RGBA")
    grad.putalpha(mask)

    # 高光：盾牌顶部一条浅色弧
    hi = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hi)
    hd.polygon(shield_points(SS), fill=(255, 255, 255, 34))
    hi.putalpha(mask)
    grad = Image.alpha_composite(grad, Image.new("RGBA", (size, size), (0, 0, 0, 0)))

    # 锁
    layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    draw_lock(ld, SS)
    grad = Image.alpha_composite(grad, layer)

    # 缩回基准尺寸
    return grad.resize((S, S), Image.LANCZOS)


def main():
    base = build_base()

    # 多尺寸 PNG
    png_sizes = [16, 32, 64, 128, 256, 512, 1024]
    for n in png_sizes:
        base.resize((n, n), Image.LANCZOS).save(os.path.join(OUT, f"icon_{n}.png"))

    # 主图
    base.resize((512, 512), Image.LANCZOS).save(os.path.join(OUT, "icon.png"))

    # Windows ICO（含多尺寸）
    ico_path = os.path.join(OUT, "icon.ico")
    base.save(ico_path, format="ICO", sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])

    # macOS ICNS（Pillow 支持，跨平台写出）
    icns_path = os.path.join(OUT, "icon.icns")
    try:
        base.save(icns_path, format="ICNS")
        print("ICNS 已生成:", icns_path)
    except Exception as exc:
        # 低版本 Pillow 不支持时，用内置打包器构造 icns
        print("Pillow ICNS 不可用，使用内置打包器:", exc)
        _fallback_icns(base, icns_path)

    print("图标生成完成，目录:", OUT)
    for name in sorted(os.listdir(OUT)):
        p = os.path.join(OUT, name)
        print(f"  {name}: {os.path.getsize(p)} bytes")


def _fallback_icns(base: Image.Image, path: str):
    """构造 icns 容器：ic07~ic10 + ic11~ic14（PNG 条目）。"""
    import struct
    entries = []
    mapping = [
        (b"icp4", 16), (b"icp5", 32), (b"icp6", 64),
        (b"ic07", 128), (b"ic08", 256), (b"ic09", 512), (b"ic10", 1024),
    ]
    for tag, n in mapping:
        buf = os.path.join(OUT, f"_tmp_{n}.png")
        base.resize((n, n), Image.LANCZOS).save(buf)
        with open(buf, "rb") as f:
            data = f.read()
        os.remove(buf)
        entries.append(tag + struct.pack(">I", len(data) + 8) + data)
    body = b"".join(entries)
    with open(path, "wb") as f:
        f.write(b"icns" + struct.pack(">I", len(body) + 8) + body)


if __name__ == "__main__":
    main()
