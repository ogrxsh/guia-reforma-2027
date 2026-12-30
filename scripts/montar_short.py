#!/usr/bin/env python3
"""Gerador reutilizável de tipografia cinética editorial (1080x1920, 30 FPS).

Lê cenas, textos e falas de `roteiro.json` usando o campo `"elemento"` para
selecionar um dos 5 moldes reutilizáveis de composição editorial em 3 camadas:
  - Topo discreto: "GUIA REFORMA 2027 // ATUALIZAÇÃO" + sinais "+" nos cantos
  - Centro (punch-in 1.06 -> 1.00 nos primeiros 6 frames):
      * card_mito
      * numero_destaque
      * recorte_dou
      * lista_icones
      * mockup_cta
  - Base: 2 linhas curtas de apoio/legenda sincronizadas à fala

Sem barra de progresso no topo e sem verde antes do CTA final.
Quando `USAR_EDGE_TTS=1`, gera narração via edge-tts (pt-BR-AntonioNeural, +15%).
"""

from __future__ import annotations

import asyncio
import json
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

# ---------------------------------------------------------------------------
# Configurações globais e paleta oficial
# ---------------------------------------------------------------------------
DEFAULT_WIDTH = 1080
DEFAULT_HEIGHT = 1920
DEFAULT_FPS = 30
DEFAULT_VOICE = "pt-BR-AntonioNeural"
DEFAULT_RATE = "+15%"

# Safe zone editorial centralizada em x=540, y ∈ [220, 1440]
CENTER_X = 540
SAFE_X_MIN = 80
SAFE_X_MAX = 1000
SAFE_WIDTH = SAFE_X_MAX - SAFE_X_MIN  # 920px
SAFE_Y_MIN = 220
SAFE_Y_MAX = 1440
HEADER_Y = 236
CONTENT_TOP = 320
CONTENT_BOTTOM = 1230
CONTENT_CENTER_Y = (CONTENT_TOP + CONTENT_BOTTOM) // 2
CAPTION_BOTTOM_Y = 1422

# Paleta oficial
COLOR_DARK_BG = "#0D1117"
COLOR_DARK_GRID = "#1B222C"
COLOR_CARD_BG = "#161B22"
COLOR_CARD_BORDER = "#30363D"
COLOR_LIGHT_BG = "#F4F6F8"
COLOR_LIGHT_GRID = "#E1E6EB"
COLOR_TEXT_DARK = "#0D1117"
COLOR_TEXT_LIGHT = "#F4F6F8"
COLOR_ALERT = "#FF4D4F"   # Mito / Alerta
COLOR_GOLD = "#F5B700"    # Autoridade / Data
COLOR_GREEN = "#00D084"   # CTA / Ação (exclusivo do mockup_cta)
COLOR_MUTED_DARK = "#8B949E"
COLOR_MUTED_LIGHT = "#57606A"
COLOR_DOU_LINE = "#2A323D"

HEADER_LABEL = "GUIA REFORMA 2027 // ATUALIZAÇÃO"

FONT_CANDIDATES = (
    "/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
)

MIN_FONT_SIZE = 32
MAX_FONT_SIZE = 108


# ---------------------------------------------------------------------------
# Utilidades de cor, fonte, wrap e easing
# ---------------------------------------------------------------------------
def hex_to_rgb(color: str) -> tuple[int, int, int]:
    color = color.lstrip("#")
    return int(color[0:2], 16), int(color[2:4], 16), int(color[4:6], 16)


def clamp01(value: float) -> float:
    return max(0.0, min(1.0, value))


def ease_out_cubic(t: float) -> float:
    t = clamp01(t)
    return 1.0 - (1.0 - t) ** 3


def blend_hex(c1: str, c2: str, ratio: float) -> str:
    r = clamp01(ratio)
    a = hex_to_rgb(c1)
    b = hex_to_rgb(c2)
    return "#{:02x}{:02x}{:02x}".format(
        int(a[0] + (b[0] - a[0]) * r),
        int(a[1] + (b[1] - a[1]) * r),
        int(a[2] + (b[2] - a[2]) * r),
    )


def _load_bold_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in FONT_CANDIDATES:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size=size)
            except OSError:
                continue
    try:
        return ImageFont.truetype("DejaVuSans-Bold.ttf", size=size)
    except OSError:
        return ImageFont.load_default()


def _text_size(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
) -> tuple[int, int]:
    bbox = draw.textbbox((0, 0), text, font=font)
    return bbox[2] - bbox[0], bbox[3] - bbox[1]


def _wrap_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    max_width: int,
) -> list[str]:
    words = text.split()
    if not words:
        return []
    lines: list[str] = []
    current = words[0]
    for word in words[1:]:
        candidate = f"{current} {word}"
        w, _ = _text_size(draw, candidate, font)
        if w <= max_width:
            current = candidate
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return lines


def fit_text_block(
    draw: ImageDraw.ImageDraw,
    text: str,
    max_width: int,
    max_height: int,
    preferred_size: int = 84,
    min_size: int = MIN_FONT_SIZE,
    line_spacing: float = 1.2,
    max_lines: int | None = None,
) -> tuple[ImageFont.FreeTypeFont | ImageFont.ImageFont, list[str], int, int]:
    """Aplica auto-wrap e auto-shrink sem cortar bordas."""
    size = max(preferred_size, min_size)
    best: tuple[ImageFont.FreeTypeFont | ImageFont.ImageFont, list[str], int, int] | None = None
    while size >= min_size:
        font = _load_bold_font(size)
        lines = _wrap_text(draw, text, font, max_width)
        max_line_w = max((_text_size(draw, line, font)[0] for line in lines), default=0)
        line_h = int(size * line_spacing)
        total_h = max(line_h * len(lines), 1)
        best = (font, lines, line_h, total_h)
        lines_ok = max_lines is None or len(lines) <= max_lines
        if max_line_w <= max_width and total_h <= max_height and lines_ok:
            return best
        size -= 2
    assert best is not None
    return best


def draw_centered_lines(
    draw: ImageDraw.ImageDraw,
    lines: list[str],
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    center_x: int,
    top_y: int,
    line_h: int,
    fill: str,
    accent_word: str | None = None,
    accent_color: str | None = None,
) -> None:
    """Desenha linhas centralizadas com suporte a 1 palavra destacada."""
    norm_accent = accent_word.strip().upper().strip(".,!?;:") if accent_word else ""
    highlighted_once = False
    for i, line in enumerate(lines):
        line_w, _ = _text_size(draw, line, font)
        x = center_x - line_w // 2
        y = top_y + i * line_h
        if not norm_accent or not accent_color:
            draw.text((x, y), line, font=font, fill=fill)
            continue

        cursor_x = x
        words = line.split(" ")
        for w_idx, word in enumerate(words):
            clean = word.upper().strip(".,!?;:")
            is_hit = (not highlighted_once) and (
                clean == norm_accent or word.upper() == accent_word.strip().upper()
            )
            color = accent_color if is_hit else fill
            if is_hit:
                highlighted_once = True
            draw.text((cursor_x, y), word, font=font, fill=color)
            word_w, _ = _text_size(draw, word, font)
            if w_idx < len(words) - 1:
                space_w, _ = _text_size(draw, " ", font)
                cursor_x += word_w + space_w


# ---------------------------------------------------------------------------
# Estrutura editorial em 3 camadas (grid, topo discreto, base de apoio)
# ---------------------------------------------------------------------------
def _draw_background_grid(
    draw: ImageDraw.ImageDraw,
    width: int,
    height: int,
    grid_color: str,
    step: int = 72,
) -> None:
    for x in range(0, width, step):
        draw.line((x, 0, x, height), fill=grid_color, width=1)
    for y in range(0, height, step):
        draw.line((0, y, width, y), fill=grid_color, width=1)


def _draw_plus_marker(
    draw: ImageDraw.ImageDraw,
    cx: int,
    cy: int,
    color: str,
    arm: int = 10,
    width: int = 2,
) -> None:
    draw.line((cx - arm, cy, cx + arm, cy), fill=color, width=width)
    draw.line((cx, cy - arm, cx, cy + arm), fill=color, width=width)


def _draw_editorial_header(
    draw: ImageDraw.ImageDraw,
    width: int,
    is_light: bool = False,
) -> None:
    """Camada 1: topo discreto com rótulo editorial e sinais '+' nos cantos."""
    fg = COLOR_MUTED_LIGHT if is_light else COLOR_MUTED_DARK
    line_col = COLOR_LIGHT_GRID if is_light else COLOR_DARK_GRID
    font = _load_bold_font(24)

    tw, th = _text_size(draw, HEADER_LABEL, font)
    tx = (width - tw) // 2
    ty = HEADER_Y
    draw.text((tx, ty), HEADER_LABEL, font=font, fill=fg)

    # Linha editorial sutil e marcas '+' nos quatro cantos da safe zone
    rule_y = ty + th + 18
    draw.line((SAFE_X_MIN, rule_y, SAFE_X_MAX, rule_y), fill=line_col, width=2)
    _draw_plus_marker(draw, SAFE_X_MIN, ty + th // 2, fg)
    _draw_plus_marker(draw, SAFE_X_MAX, ty + th // 2, fg)
    _draw_plus_marker(draw, SAFE_X_MIN, SAFE_Y_MAX, fg)
    _draw_plus_marker(draw, SAFE_X_MAX, SAFE_Y_MAX, fg)


def _split_caption_two_line_blocks(fala: str, max_words: int = 8) -> list[str]:
    """Divide a fala em blocos curtos pensados para 2 linhas de apoio."""
    words = fala.split()
    if not words:
        return []
    if len(words) <= max_words:
        return [" ".join(words)]
    chunks: list[str] = []
    idx = 0
    while idx < len(words):
        remaining = len(words) - idx
        if remaining <= max_words:
            chunks.append(" ".join(words[idx:]))
            break
        take = 6 if remaining >= 12 else max(4, remaining // 2 + remaining % 2)
        chunks.append(" ".join(words[idx : idx + take]))
        idx += take
    return chunks


def _draw_editorial_caption(
    draw: ImageDraw.ImageDraw,
    fala: str,
    progress: float,
    is_light: bool = False,
) -> None:
    """Camada 3: 2 linhas curtas de apoio/legenda sincronizadas à fala."""
    blocks = _split_caption_two_line_blocks(fala)
    if not blocks:
        return
    idx = min(int(clamp01(progress) * len(blocks)), len(blocks) - 1)
    text = blocks[idx]
    fg = COLOR_TEXT_DARK if is_light else COLOR_TEXT_LIGHT
    accent = COLOR_LIGHT_GRID if is_light else COLOR_CARD_BORDER

    font, lines, line_h, total_h = fit_text_block(
        draw,
        text,
        max_width=SAFE_WIDTH - 56,
        max_height=136,
        preferred_size=40,
        min_size=30,
        line_spacing=1.24,
        max_lines=2,
    )
    top_y = CAPTION_BOTTOM_Y - total_h
    draw.line((CENTER_X - 48, top_y - 24, CENTER_X + 48, top_y - 24), fill=accent, width=3)
    draw_centered_lines(draw, lines, font, CENTER_X, top_y, line_h, fg)


def _apply_punch_in_layer(
    base_img: Image.Image,
    layer: Image.Image,
    t: float,
    fps: int = DEFAULT_FPS,
    shake_xy: tuple[int, int] = (0, 0),
    duration: float = 0.0,
) -> Image.Image:
    """Aplica punch-in leve 1.06 -> 1.00 (6 frames) e micro-zoom contínuo 1.00 -> 1.03."""
    punch_duration = 6.0 / max(fps, 1)
    p_in = ease_out_cubic(clamp01(t / punch_duration))
    punch_scale = 1.06 - 0.06 * p_in
    zoom_progress = clamp01(t / max(duration, 0.01)) if duration > 0 else 0.0
    drift_scale = 1.00 + 0.03 * zoom_progress
    scale = punch_scale * drift_scale

    w, h = base_img.size
    if abs(scale - 1.0) > 0.001:
        nw = max(1, int(round(w * scale)))
        nh = max(1, int(round(h * scale)))
        scaled = layer.resize((nw, nh), Image.Resampling.BILINEAR)
        ox = (w - nw) // 2 + shake_xy[0]
        oy = (h - nh) // 2 + shake_xy[1]
        base_img.paste(scaled, (ox, oy), scaled)
    else:
        base_img.paste(layer, shake_xy, layer)
    return base_img


def _new_editorial_frame(
    width: int,
    height: int,
    is_light: bool = False,
) -> tuple[Image.Image, ImageDraw.ImageDraw, Image.Image, ImageDraw.ImageDraw]:
    bg = COLOR_LIGHT_BG if is_light else COLOR_DARK_BG
    grid = COLOR_LIGHT_GRID if is_light else COLOR_DARK_GRID
    base = Image.new("RGB", (width, height), hex_to_rgb(bg))
    base_draw = ImageDraw.Draw(base)
    _draw_background_grid(base_draw, width, height, grid)
    _draw_editorial_header(base_draw, width, is_light=is_light)

    layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    layer_draw = ImageDraw.Draw(layer)
    return base, base_draw, layer, layer_draw


# ---------------------------------------------------------------------------
# Os 5 moldes reutilizáveis via campo "elemento"
# ---------------------------------------------------------------------------
def render_card_mito(
    cena: dict[str, Any],
    t: float,
    duration: float,
    width: int,
    height: int,
    fps: int = DEFAULT_FPS,
) -> Image.Image:
    """Molde 1: card_mito (#161B22, selo MITO, 1 palavra em #FF4D4F, X após 0.9s + shake)."""
    progress = clamp01(t / max(duration, 0.01))
    base, base_draw, layer, draw = _new_editorial_frame(width, height, is_light=False)

    # Texto 100% legível entre 0.0s e 0.9s; X vermelho risca a partir de 0.9s
    x_anim = clamp01((t - 0.90) / 0.42)
    shake_xy = (0, 0)
    if 0.90 <= t <= 1.55:
        decay = 1.0 - (t - 0.90) / 0.65
        shake_xy = (
            int(math.sin(t * 78.0) * 14.0 * decay),
            int(math.cos(t * 64.0) * 8.0 * decay),
        )

    card_left, card_right = 88, 992
    card_top, card_bottom = 450, 1090
    draw.rounded_rectangle(
        (card_left, card_top, card_right, card_bottom),
        radius=32,
        fill=COLOR_CARD_BG,
        outline=COLOR_CARD_BORDER,
        width=4,
    )

    # Selo "MITO"
    selo = str(cena.get("selo", "MITO")).upper()
    selo_font = _load_bold_font(34)
    sw, sh = _text_size(draw, selo, selo_font)
    badge_w, badge_h = sw + 56, sh + 28
    bx = CENTER_X - badge_w // 2
    by = card_top + 64
    draw.rounded_rectangle(
        (bx, by, bx + badge_w, by + badge_h),
        radius=16,
        fill=COLOR_ALERT,
    )
    draw.text((CENTER_X - sw // 2, by + 11), selo, font=selo_font, fill=COLOR_TEXT_DARK)

    # Título com 1 palavra em #FF4D4F
    titulo = str(cena.get("titulo") or cena.get("texto", "")).upper()
    palavra_alerta = str(
        cena.get("palavra_alerta") or (titulo.split()[-1] if titulo.split() else "")
    )
    font, lines, line_h, total_h = fit_text_block(
        draw,
        titulo,
        max_width=(card_right - card_left) - 96,
        max_height=380,
        preferred_size=82,
        min_size=56,
        line_spacing=1.22,
    )
    title_top = by + badge_h + max(48, (card_bottom - (by + badge_h) - total_h) // 2 - 20)
    draw_centered_lines(
        draw,
        lines,
        font,
        CENTER_X,
        title_top,
        line_h,
        COLOR_TEXT_LIGHT,
        accent_word=palavra_alerta,
        accent_color=COLOR_ALERT,
    )

    # X vermelho diagonal sobre o card a partir de 0.9s
    if x_anim > 0:
        x1, y1 = card_left + 72, card_top + 165
        x2, y2 = card_right - 72, card_bottom - 88
        stroke = 22
        p1 = clamp01(x_anim * 2.0)
        p2 = clamp01((x_anim - 0.35) / 0.65)
        if p1 > 0:
            draw.line(
                (x1, y1, int(x1 + (x2 - x1) * p1), int(y1 + (y2 - y1) * p1)),
                fill=COLOR_ALERT,
                width=stroke,
            )
        if p2 > 0:
            draw.line(
                (x2, y1, int(x2 - (x2 - x1) * p2), int(y1 + (y2 - y1) * p2)),
                fill=COLOR_ALERT,
                width=stroke,
            )

    _apply_punch_in_layer(base, layer, t, fps=fps, shake_xy=shake_xy, duration=duration)
    _draw_editorial_caption(base_draw, str(cena.get("fala", "")), progress, is_light=False)
    return base


def render_numero_destaque(
    cena: dict[str, Any],
    t: float,
    duration: float,
    width: int,
    height: int,
    fps: int = DEFAULT_FPS,
) -> Image.Image:
    """Molde 2: numero_destaque (fundo claro #F4F6F8 + grid #E1E6EB + marca d'água sutil)."""
    progress = clamp01(t / max(duration, 0.01))
    base, base_draw, layer, draw = _new_editorial_frame(width, height, is_light=True)

    # Marca d'água gigante e bem sutil ao fundo ("2027" / "01/03")
    wm_main = str(cena.get("marca_dagua", "2027")).upper()
    wm_sub = str(cena.get("marca_dagua_sub", "01/03")).upper()
    wm_color = blend_hex(COLOR_LIGHT_BG, COLOR_LIGHT_GRID, 0.30)

    wm_font = _load_bold_font(310)
    ww, wh = _text_size(base_draw, wm_main, wm_font)
    base_draw.text((CENTER_X - ww // 2, 410), wm_main, font=wm_font, fill=wm_color)

    wm_sub_font = _load_bold_font(150)
    wsw, _ = _text_size(base_draw, wm_sub, wm_sub_font)
    base_draw.text((CENTER_X - wsw // 2, 855), wm_sub, font=wm_sub_font, fill=wm_color)

    # Número/data principal em destaque
    destaque = str(cena.get("destaque", "01/03")).upper()
    titulo = str(cena.get("titulo") or cena.get("texto", "")).upper()

    dest_font, dest_lines, dest_lh, dest_h = fit_text_block(
        draw,
        destaque,
        max_width=SAFE_WIDTH - 64,
        max_height=240,
        preferred_size=156,
        min_size=92,
        line_spacing=1.08,
    )
    dest_top = 560
    draw_centered_lines(draw, dest_lines, dest_font, CENTER_X, dest_top, dest_lh, COLOR_TEXT_DARK)

    # Linha divisória discreta + frase de impacto
    rule_y = dest_top + dest_h + 44
    draw.rounded_rectangle((CENTER_X - 110, rule_y, CENTER_X + 110, rule_y + 8), radius=4, fill=COLOR_TEXT_DARK)

    title_font, title_lines, title_lh, _ = fit_text_block(
        draw,
        titulo,
        max_width=SAFE_WIDTH - 96,
        max_height=260,
        preferred_size=68,
        min_size=48,
        line_spacing=1.22,
    )
    draw_centered_lines(draw, title_lines, title_font, CENTER_X, rule_y + 52, title_lh, COLOR_TEXT_DARK)

    _apply_punch_in_layer(base, layer, t, fps=fps, duration=duration)
    _draw_editorial_caption(base_draw, str(cena.get("fala", "")), progress, is_light=True)
    return base


def render_recorte_dou(
    cena: dict[str, Any],
    t: float,
    duration: float,
    width: int,
    height: int,
    fps: int = DEFAULT_FPS,
) -> Image.Image:
    """Molde 3: recorte_dou (cabeçalho oficial, linhas simuladas de DOU, marca-texto #F5B700)."""
    progress = clamp01(t / max(duration, 0.01))
    marker_progress = ease_out_cubic(clamp01((t - 0.35) / 0.85))
    base, base_draw, layer, draw = _new_editorial_frame(width, height, is_light=False)

    card_left, card_right = 88, 992
    card_top, card_bottom = 415, 1135
    draw.rounded_rectangle(
        (card_left, card_top, card_right, card_bottom),
        radius=28,
        fill=COLOR_CARD_BG,
        outline=COLOR_CARD_BORDER,
        width=4,
    )

    # Faixa superior estilo recorte oficial
    draw.rounded_rectangle(
        (card_left + 32, card_top + 32, card_left + 52, card_top + 116),
        radius=6,
        fill=COLOR_GOLD,
    )
    cabecalho = str(cena.get("cabecalho", "ATO CONJUNTO RFB/CGIBS Nº 27")).upper()
    subtitulo = str(cena.get("subtitulo", "DIÁRIO OFICIAL DA UNIÃO • VIGÊNCIA")).upper()
    hdr_font, hdr_lines, hdr_lh, hdr_h = fit_text_block(
        draw,
        cabecalho,
        max_width=(card_right - card_left) - 120,
        max_height=100,
        preferred_size=36,
        min_size=28,
        line_spacing=1.18,
        max_lines=2,
    )
    for i, line in enumerate(hdr_lines):
        draw.text((card_left + 72, card_top + 34 + i * hdr_lh), line, font=hdr_font, fill=COLOR_TEXT_LIGHT)

    sub_font = _load_bold_font(22)
    draw.text((card_left + 72, card_top + 42 + hdr_h), subtitulo, font=sub_font, fill=COLOR_MUTED_DARK)

    # Divisor do recorte
    sep_y = card_top + 150
    draw.line((card_left + 36, sep_y, card_right - 36, sep_y), fill=COLOR_CARD_BORDER, width=2)

    # Linhas simuladas de documento DOU (acima e abaixo da data)
    line_left = card_left + 52
    line_max_w = (card_right - card_left) - 104
    top_bars = (0.96, 0.84, 0.72)
    for i, frac in enumerate(top_bars):
        ly = sep_y + 40 + i * 34
        draw.rounded_rectangle((line_left, ly, int(line_left + line_max_w * frac), ly + 14), radius=7, fill=COLOR_DOU_LINE)

    # Data destacada com marca-texto #F5B700 cobrindo 100% da data com folga lateral (+16px)
    destaque = str(cena.get("destaque", "01/03/2027")).upper()
    dest_font, dest_lines, dest_lh, dest_h = fit_text_block(
        draw,
        destaque,
        max_width=line_max_w - 84,
        max_height=160,
        preferred_size=98,
        min_size=64,
    )
    dest_top = sep_y + 188
    for i, line in enumerate(dest_lines):
        lw, _ = _text_size(draw, line, dest_font)
        x = CENTER_X - lw // 2
        y = dest_top + i * dest_lh
        bbox = draw.textbbox((x, y), line, font=dest_font)
        pad_x, pad_y = 42, 18  # 26px base + 16px folga lateral extra sem cortar o "7"
        rect_left = max(card_left + 28, bbox[0] - pad_x)
        rect_right = min(card_right - 28, bbox[2] + pad_x)
        full_w = rect_right - rect_left
        anim_w = int(math.ceil(full_w * marker_progress))
        if anim_w > 0:
            draw.rounded_rectangle(
                (rect_left, bbox[1] - pad_y, rect_left + anim_w, bbox[3] + pad_y),
                radius=12,
                fill=COLOR_GOLD,
            )
        txt_color = COLOR_TEXT_DARK if marker_progress > 0.42 else COLOR_TEXT_LIGHT
        draw.text((x, y), line, font=dest_font, fill=txt_color)

    # Linhas simuladas inferiores do DOU
    bottom_bars = (0.92, 0.68, 0.82)
    for i, frac in enumerate(bottom_bars):
        ly = dest_top + dest_h + 68 + i * 34
        if ly + 14 < card_bottom - 36:
            draw.rounded_rectangle(
                (line_left, ly, int(line_left + line_max_w * frac), ly + 14),
                radius=7,
                fill=COLOR_DOU_LINE,
            )

    _apply_punch_in_layer(base, layer, t, fps=fps, duration=duration)
    _draw_editorial_caption(base_draw, str(cena.get("fala", "")), progress, is_light=False)
    return base


def render_lista_icones(
    cena: dict[str, Any],
    t: float,
    duration: float,
    width: int,
    height: int,
    fps: int = DEFAULT_FPS,
) -> Image.Image:
    """Molde 4: lista_icones (2-3 linhas empilhadas com ícones #F5B700 ou #FF4D4F, sem verde)."""
    progress = clamp01(t / max(duration, 0.01))
    base, base_draw, layer, draw = _new_editorial_frame(width, height, is_light=False)

    titulo = str(cena.get("titulo") or cena.get("texto", "")).upper()
    title_font, title_lines, title_lh, title_h = fit_text_block(
        draw,
        titulo,
        max_width=SAFE_WIDTH - 48,
        max_height=190,
        preferred_size=68,
        min_size=48,
        line_spacing=1.18,
    )
    title_top = 392
    draw_centered_lines(draw, title_lines, title_font, CENTER_X, title_top, title_lh, COLOR_TEXT_LIGHT)

    raw_itens = cena.get("itens") or []
    itens = raw_itens[:3] if isinstance(raw_itens, list) else []
    row_top = title_top + title_h + 56
    row_h = 136
    row_gap = 28
    card_left, card_right = 88, 992

    for idx, item in enumerate(itens):
        if isinstance(item, dict):
            texto_item = str(item.get("texto", ""))
            cor_item = str(item.get("cor", COLOR_GOLD))
            icone = str(item.get("icone", "!"))
        else:
            texto_item = str(item)
            cor_item = COLOR_GOLD
            icone = "•"

        # Garante ausência absoluta de verde no meio do vídeo
        if cor_item.upper() == COLOR_GREEN:
            cor_item = COLOR_GOLD

        # Entrada escalonada suave
        appear = ease_out_cubic(clamp01((t - idx * 0.22) / 0.35))
        slide_y = int((1.0 - appear) * 28)
        y1 = row_top + idx * (row_h + row_gap) + slide_y
        y2 = y1 + row_h

        draw.rounded_rectangle(
            (card_left, y1, card_right, y2),
            radius=24,
            fill=COLOR_CARD_BG,
            outline=COLOR_CARD_BORDER,
            width=3,
        )

        # Ícone / marcador circular à esquerda
        cx = card_left + 72
        cy = (y1 + y2) // 2
        r = 34
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=cor_item)
        icon_font = _load_bold_font(40)
        iw, ih = _text_size(draw, icone, icon_font)
        draw.text((cx - iw // 2, cy - ih // 2 - 4), icone, font=icon_font, fill=COLOR_TEXT_DARK)

        # Texto da linha
        text_left = card_left + 136
        item_font, item_lines, item_lh, item_total_h = fit_text_block(
            draw,
            texto_item,
            max_width=(card_right - text_left) - 42,
            max_height=row_h - 24,
            preferred_size=40,
            min_size=30,
            line_spacing=1.18,
            max_lines=2,
        )
        ty = y1 + (row_h - item_total_h) // 2
        for li, line in enumerate(item_lines):
            draw.text((text_left, ty + li * item_lh), line, font=item_font, fill=COLOR_TEXT_LIGHT)

    _apply_punch_in_layer(base, layer, t, fps=fps, duration=duration)
    _draw_editorial_caption(base_draw, str(cena.get("fala", "")), progress, is_light=False)
    return base


def render_mockup_cta(
    cena: dict[str, Any],
    t: float,
    duration: float,
    width: int,
    height: int,
    fps: int = DEFAULT_FPS,
) -> Image.Image:
    """Molde 5: mockup_cta (moldura limpa de celular/card com destaque exclusivo em #00D084)."""
    progress = clamp01(t / max(duration, 0.01))
    pulse = 1.0 + 0.025 * math.sin(t * 5.2)
    base, base_draw, layer, draw = _new_editorial_frame(width, height, is_light=False)

    # Moldura limpa de smartphone centralizada
    phone_w, phone_h = 620, 810
    px1 = CENTER_X - phone_w // 2
    px2 = CENTER_X + phone_w // 2
    py1 = 365
    py2 = py1 + phone_h

    draw.rounded_rectangle(
        (px1, py1, px2, py2),
        radius=54,
        fill=COLOR_CARD_BG,
        outline=COLOR_CARD_BORDER,
        width=6,
    )
    # Notch / barra superior discreta do celular
    draw.rounded_rectangle((CENTER_X - 78, py1 + 26, CENTER_X + 78, py1 + 42), radius=8, fill=COLOR_DARK_GRID)

    # Tela interna
    sx1, sy1, sx2, sy2 = px1 + 26, py1 + 72, px2 - 26, py2 - 48
    draw.rounded_rectangle(
        (sx1, sy1, sx2, sy2),
        radius=34,
        fill=COLOR_DARK_BG,
        outline=COLOR_DARK_GRID,
        width=2,
    )

    selo = str(cena.get("selo", "SIMULADOR RÁPIDO")).upper()
    selo_font = _load_bold_font(24)
    sw, sh = _text_size(draw, selo, selo_font)
    draw.rounded_rectangle(
        (CENTER_X - sw // 2 - 24, sy1 + 48, CENTER_X + sw // 2 + 24, sy1 + 48 + sh + 22),
        radius=12,
        fill=COLOR_CARD_BG,
        outline=COLOR_CARD_BORDER,
        width=2,
    )
    draw.text((CENTER_X - sw // 2, sy1 + 57), selo, font=selo_font, fill=COLOR_MUTED_DARK)

    # Título principal do CTA
    texto = str(cena.get("texto", "TESTE GRÁTIS • 1 MIN")).upper()
    font, lines, line_h, total_h = fit_text_block(
        draw,
        texto,
        max_width=(sx2 - sx1) - 64,
        max_height=220,
        preferred_size=64,
        min_size=44,
        line_spacing=1.22,
    )
    draw_centered_lines(draw, lines, font, CENTER_X, sy1 + 150, line_h, COLOR_TEXT_LIGHT)

    # Linhas simuladas curtas dentro do app
    for i, frac in enumerate((0.78, 0.56)):
        ly = sy1 + 170 + total_h + 44 + i * 32
        bar_w = int(((sx2 - sx1) - 120) * frac)
        draw.rounded_rectangle(
            (CENTER_X - bar_w // 2, ly, CENTER_X + bar_w // 2, ly + 14),
            radius=7,
            fill=COLOR_DARK_GRID,
        )

    # Botão verde #00D084 (único uso do verde em todo o vídeo)
    subtexto = str(cena.get("subtexto", "LINK NA BIO")).upper()
    btn_w = int(((sx2 - sx1) - 72) * pulse)
    btn_h = 104
    bx1 = CENTER_X - btn_w // 2
    bx2 = CENTER_X + btn_w // 2
    by2 = sy2 - 58
    by1 = by2 - btn_h
    draw.rounded_rectangle((bx1, by1, bx2, by2), radius=24, fill=COLOR_GREEN)

    btn_label = f"{subtexto}  →"
    btn_font, btn_lines, btn_lh, btn_total_h = fit_text_block(
        draw,
        btn_label,
        max_width=btn_w - 36,
        max_height=btn_h - 16,
        preferred_size=42,
        min_size=30,
    )
    draw_centered_lines(
        draw,
        btn_lines,
        btn_font,
        CENTER_X,
        by1 + (btn_h - btn_total_h) // 2,
        btn_lh,
        COLOR_TEXT_DARK,
    )

    # Barra home discreta do celular
    draw.rounded_rectangle((CENTER_X - 96, py2 - 26, CENTER_X + 96, py2 - 18), radius=4, fill=COLOR_CARD_BORDER)

    _apply_punch_in_layer(base, layer, t, fps=fps, duration=duration)
    _draw_editorial_caption(base_draw, str(cena.get("fala", "")), progress, is_light=False)
    return base


ELEMENT_RENDERERS = {
    "card_mito": render_card_mito,
    "numero_destaque": render_numero_destaque,
    "recorte_dou": render_recorte_dou,
    "lista_icones": render_lista_icones,
    "mockup_cta": render_mockup_cta,
}


# ---------------------------------------------------------------------------
# Áudio (edge-tts opcional via USAR_EDGE_TTS=1) e pipeline FFmpeg
# ---------------------------------------------------------------------------
async def _sintetizar_edge_tts(text: str, output_mp3: Path, voice: str, rate: str) -> None:
    import edge_tts

    communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate)
    await communicate.save(str(output_mp3))


def gerar_audio_cena(
    fala: str,
    output_mp3: Path,
    voice: str = DEFAULT_VOICE,
    rate: str = DEFAULT_RATE,
) -> bool:
    """Gera áudio com edge-tts quando USAR_EDGE_TTS=1."""
    if os.environ.get("USAR_EDGE_TTS") != "1":
        return False
    asyncio.run(_sintetizar_edge_tts(fala, output_mp3, voice=voice, rate=rate))
    return output_mp3.exists() and output_mp3.stat().st_size > 0


def obter_duracao_audio(audio_path: Path, fallback: float) -> float:
    """Consulta duração via ffprobe quando houver áudio gerado."""
    if not audio_path.exists():
        return fallback
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(audio_path),
    ]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, check=True)
        return max(float(res.stdout.strip()), 1.0)
    except Exception:
        return fallback


def carregar_roteiro(roteiro_path: Path) -> dict[str, Any]:
    with roteiro_path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    if "cenas" not in data or not isinstance(data["cenas"], list):
        raise ValueError("roteiro.json inválido: campo 'cenas' ausente ou não é lista.")
    return data


def montar_video(roteiro_path: Path, output_path: Path) -> None:
    roteiro = carregar_roteiro(roteiro_path)
    width = int(roteiro.get("largura", DEFAULT_WIDTH))
    height = int(roteiro.get("altura", DEFAULT_HEIGHT))
    fps = int(roteiro.get("fps", DEFAULT_FPS))
    voice = str(roteiro.get("voz", DEFAULT_VOICE))
    rate = str(roteiro.get("velocidade", DEFAULT_RATE))
    cenas: list[dict[str, Any]] = roteiro["cenas"]

    with tempfile.TemporaryDirectory(prefix="short_cinetico_") as tmp:
        tmp_dir = Path(tmp)
        audio_paths: list[Path] = []
        durations: list[float] = []

        for idx, cena in enumerate(cenas, start=1):
            fala = str(cena.get("fala", ""))
            fallback_dur = float(cena.get("duracao_padrao", 5.0))
            mp3 = tmp_dir / f"cena_{idx:02d}.mp3"
            has_audio = gerar_audio_cena(fala, mp3, voice=voice, rate=rate)
            if has_audio:
                audio_paths.append(mp3)
                durations.append(obter_duracao_audio(mp3, fallback_dur))
            else:
                durations.append(fallback_dur)

        output_path.parent.mkdir(parents=True, exist_ok=True)
        cmd = [
            "ffmpeg",
            "-y",
            "-f",
            "rawvideo",
            "-vcodec",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{width}x{height}",
            "-r",
            str(fps),
            "-i",
            "-",
        ]

        concat_file: Path | None = None
        if len(audio_paths) == len(cenas) and audio_paths:
            concat_file = tmp_dir / "audios.txt"
            concat_file.write_text(
                "\n".join(f"file '{p.as_posix()}'" for p in audio_paths) + "\n",
                encoding="utf-8",
            )
            cmd.extend(["-f", "concat", "-safe", "0", "-i", str(concat_file), "-shortest"])

        cmd.extend(
            [
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-preset",
                "medium",
                "-crf",
                "20",
                str(output_path),
            ]
        )

        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        assert proc.stdin is not None
        try:
            for cena, duration in zip(cenas, durations):
                elemento = str(cena.get("elemento", "lista_icones"))
                renderer = ELEMENT_RENDERERS.get(elemento)
                if renderer is None:
                    raise ValueError(f"Elemento desconhecido no roteiro.json: {elemento!r}")
                total_frames = max(1, int(round(duration * fps)))
                for frame_idx in range(total_frames):
                    t = frame_idx / fps
                    frame = renderer(cena, t, duration, width, height, fps=fps)
                    proc.stdin.write(frame.tobytes())
        finally:
            proc.stdin.close()
        ret = proc.wait()
        if ret != 0:
            raise RuntimeError(f"ffmpeg retornou código de erro {ret}")


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    repo_root = Path(__file__).resolve().parent.parent
    roteiro_path = Path(args[0]) if len(args) >= 1 else Path(os.environ.get("ROTEIRO_PATH", repo_root / "roteiro.json"))
    output_path = Path(args[1]) if len(args) >= 2 else Path(os.environ.get("OUTPUT_PATH", repo_root / "short_final.mp4"))
    montar_video(roteiro_path, output_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
