#!/usr/bin/env python3
"""Gerador reutilizável de tipografia cinética (1080x1920, 30 FPS).

Lê todas as cenas, textos e falas do arquivo externo `roteiro.json` e renderiza
cada cena usando o tema visual especificado:
  - gancho_mito: fundo #0D1117, texto #F4F6F8, X vermelho (#FF4D4F) com micro-shake
  - virada_clara: inversão total (fundo #F4F6F8, texto #0D1117 em punch-in)
  - prova_documento: fundo #0D1117, card #161B22, borda #30363D, marca-texto #F5B700
  - pratica: fundo #0D1117, texto #F4F6F8, sublinhado/selo fino #F5B700 na palavra-chave
  - cta_final: fundo #0D1117, card #161B22, texto #F4F6F8, botão/seta #00D084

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
# Configurações globais e paleta obrigatória
# ---------------------------------------------------------------------------
DEFAULT_WIDTH = 1080
DEFAULT_HEIGHT = 1920
DEFAULT_FPS = 30
DEFAULT_VOICE = "pt-BR-AntonioNeural"
DEFAULT_RATE = "+15%"

# Safe zone obrigatória: x ∈ [64, 884] (máx 820px), y ∈ [220, 1440]
SAFE_X_MIN = 64
SAFE_X_MAX = 884
SAFE_WIDTH = SAFE_X_MAX - SAFE_X_MIN  # 820px
SAFE_Y_MIN = 220
SAFE_Y_MAX = 1440
SAFE_HEIGHT = SAFE_Y_MAX - SAFE_Y_MIN  # 1220px
SAFE_CENTER_X = (SAFE_X_MIN + SAFE_X_MAX) // 2
SAFE_CENTER_Y = (SAFE_Y_MIN + SAFE_Y_MAX) // 2

# Paleta de cores exata
COLOR_DARK_BG = "#0D1117"
COLOR_CARD_BG = "#161B22"
COLOR_CARD_BORDER = "#30363D"
COLOR_LIGHT = "#F4F6F8"
COLOR_RED_X = "#FF4D4F"
COLOR_YELLOW = "#F5B700"
COLOR_GREEN = "#00D084"  # Uso exclusivo no cta_final

FONT_CANDIDATES = (
    "/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
)

MIN_FONT_SIZE = 72
MAX_FONT_SIZE = 104


# ---------------------------------------------------------------------------
# Utilidades de fonte e texto (auto-wrap / auto-shrink)
# ---------------------------------------------------------------------------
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
    preferred_size: int = MAX_FONT_SIZE,
    min_size: int = MIN_FONT_SIZE,
    line_spacing: float = 1.18,
) -> tuple[ImageFont.FreeTypeFont | ImageFont.ImageFont, list[str], int, int]:
    """Aplica auto-wrap e auto-shrink sem cortar bordas."""
    # Tenta dentro da faixa principal (72..104px) e só reduz abaixo se necessário
    # para garantir que textos longos nunca ultrapassem a safe zone.
    size = max(preferred_size, min_size)
    floor = min(min_size, 36)
    best: tuple[ImageFont.FreeTypeFont | ImageFont.ImageFont, list[str], int, int] | None = None

    while size >= floor:
        font = _load_bold_font(size)
        lines = _wrap_text(draw, text, font, max_width)
        widths = [_text_size(draw, line, font)[0] for line in lines] or [0]
        max_line_w = max(widths)
        line_h = int(size * line_spacing)
        total_h = max(line_h * len(lines), 1)
        best = (font, lines, line_h, total_h)
        if max_line_w <= max_width and total_h <= max_height:
            return best
        size -= 2

    assert best is not None
    return best


def split_speech_blocks(text: str, min_words: int = 3, max_words: int = 5) -> list[str]:
    """Divide a fala em blocos confortáveis de leitura (3 a 5 palavras)."""
    words = text.split()
    if not words:
        return []
    if len(words) <= max_words:
        return [" ".join(words)]

    chunks: list[list[str]] = []
    idx = 0
    while idx < len(words):
        remaining = len(words) - idx
        if remaining <= max_words:
            chunks.append(words[idx:])
            break
        take = 4 if remaining >= 8 else max(min_words, min(max_words, remaining // 2 + remaining % 2))
        chunks.append(words[idx : idx + take])
        idx += take

    if len(chunks) >= 2 and len(chunks[-1]) < min_words:
        while len(chunks[-1]) < min_words and len(chunks[-2]) > min_words:
            chunks[-1].insert(0, chunks[-2].pop())

    return [" ".join(chunk) for chunk in chunks]


# ---------------------------------------------------------------------------
# Funções de easing e animação
# ---------------------------------------------------------------------------
def clamp01(value: float) -> float:
    return max(0.0, min(1.0, value))


def ease_out_cubic(t: float) -> float:
    t = clamp01(t)
    return 1.0 - (1.0 - t) ** 3


def ease_out_back(t: float) -> float:
    t = clamp01(t)
    c1 = 1.70158
    c3 = c1 + 1.0
    return 1.0 + c3 * (t - 1.0) ** 3 + c1 * (t - 1.0) ** 2


def hex_to_rgb(color: str) -> tuple[int, int, int]:
    color = color.lstrip("#")
    return int(color[0:2], 16), int(color[2:4], 16), int(color[4:6], 16)


def draw_centered_lines(
    draw: ImageDraw.ImageDraw,
    lines: list[str],
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    center_x: int,
    top_y: int,
    line_h: int,
    fill: str,
    highlight_word: str | None = None,
    highlight_color: str | None = None,
    highlight_progress: float = 0.0,
) -> None:
    """Desenha linhas centralizadas dentro da safe zone com destaque opcional."""
    norm_key = highlight_word.strip().upper().strip(".,!?") if highlight_word else ""
    for i, line in enumerate(lines):
        line_w, line_actual_h = _text_size(draw, line, font)
        x = center_x - line_w // 2
        y = top_y + i * line_h
        draw.text((x, y), line, font=font, fill=fill)

        if norm_key and highlight_color and highlight_progress > 0:
            cursor_x = x
            words = line.split(" ")
            for w_idx, word in enumerate(words):
                clean = word.upper().strip(".,!?")
                word_w, _ = _text_size(draw, word, font)
                if clean == norm_key:
                    underline_y = y + line_actual_h + 12
                    anim_w = int(word_w * ease_out_cubic(highlight_progress))
                    if anim_w > 0:
                        draw.rounded_rectangle(
                            (cursor_x, underline_y, cursor_x + anim_w, underline_y + 10),
                            radius=5,
                            fill=highlight_color,
                        )
                if w_idx < len(words) - 1:
                    space_w, _ = _text_size(draw, " ", font)
                    cursor_x += word_w + space_w


def draw_subtitle_block(
    draw: ImageDraw.ImageDraw,
    fala: str,
    progress: float,
    color: str,
    y_bottom: int = SAFE_Y_MAX - 24,
) -> None:
    """Exibe a fala em blocos de 3 a 5 palavras sincronizados com o progresso."""
    blocks = split_speech_blocks(fala, min_words=3, max_words=5)
    if not blocks:
        return
    idx = min(int(clamp01(progress) * len(blocks)), len(blocks) - 1)
    block = blocks[idx]
    font, lines, line_h, total_h = fit_text_block(
        draw,
        block,
        max_width=SAFE_WIDTH - 24,
        max_height=220,
        preferred_size=50,
        min_size=38,
        line_spacing=1.22,
    )
    top_y = max(SAFE_Y_MIN, y_bottom - total_h)
    draw_centered_lines(draw, lines, font, SAFE_CENTER_X, top_y, line_h, color)


# ---------------------------------------------------------------------------
# Renderizadores por tema (SEM barra de progresso no topo)
# ---------------------------------------------------------------------------
def render_gancho_mito(
    cena: dict[str, Any],
    t: float,
    duration: float,
    width: int,
    height: int,
) -> Image.Image:
    """Fundo #0D1117, texto #F4F6F8, X vermelho (#FF4D4F) com leve micro-shake."""
    progress = clamp01(t / max(duration, 0.01))
    x_anim = clamp01((t - 0.55) / 0.45)

    # Micro-shake enquanto o X corta o mito
    shake_x = 0
    shake_y = 0
    if 0.55 <= t <= 1.25:
        decay = 1.0 - (t - 0.55) / 0.70
        shake_x = int(math.sin(t * 72.0) * 14.0 * decay)
        shake_y = int(math.cos(t * 60.0) * 8.0 * decay)

    img = Image.new("RGB", (width, height), hex_to_rgb(COLOR_DARK_BG))
    draw = ImageDraw.Draw(img)

    texto = str(cena.get("texto", "")).upper()
    font, lines, line_h, total_h = fit_text_block(
        draw,
        texto,
        max_width=SAFE_WIDTH - 32,
        max_height=560,
        preferred_size=96,
        min_size=72,
    )

    block_top = SAFE_CENTER_Y - 120 - total_h // 2 + shake_y
    draw_centered_lines(
        draw,
        lines,
        font,
        SAFE_CENTER_X + shake_x,
        block_top,
        line_h,
        COLOR_LIGHT,
    )

    # X vermelho diagonal cortando o bloco de texto
    if x_anim > 0:
        x_left = SAFE_X_MIN + 24 + shake_x
        x_right = SAFE_X_MAX - 24 + shake_x
        y_top = max(SAFE_Y_MIN + 60, block_top - 36)
        y_bottom = min(SAFE_Y_MAX - 260, block_top + total_h + 36)
        stroke = 24

        p1 = clamp01(x_anim * 2.0)
        p2 = clamp01((x_anim - 0.35) / 0.65)
        if p1 > 0:
            draw.line(
                (x_left, y_top, int(x_left + (x_right - x_left) * p1), int(y_top + (y_bottom - y_top) * p1)),
                fill=COLOR_RED_X,
                width=stroke,
            )
        if p2 > 0:
            draw.line(
                (x_right, y_top, int(x_right - (x_right - x_left) * p2), int(y_top + (y_bottom - y_top) * p2)),
                fill=COLOR_RED_X,
                width=stroke,
            )

    draw_subtitle_block(draw, str(cena.get("fala", "")), progress, COLOR_LIGHT)
    return img


def render_virada_clara(
    cena: dict[str, Any],
    t: float,
    duration: float,
    width: int,
    height: int,
) -> Image.Image:
    """Inversão total: fundo #F4F6F8, texto #0D1117 gigante em punch-in (sem cor extra)."""
    progress = clamp01(t / max(duration, 0.01))
    punch = ease_out_back(min(t / 0.35, 1.0))
    scale = 0.80 + 0.20 * punch

    img = Image.new("RGB", (width, height), hex_to_rgb(COLOR_LIGHT))
    draw = ImageDraw.Draw(img)

    texto = str(cena.get("texto", "")).upper()
    target_size = max(MIN_FONT_SIZE, min(MAX_FONT_SIZE, int(104 * scale)))
    font, lines, line_h, total_h = fit_text_block(
        draw,
        texto,
        max_width=SAFE_WIDTH - 24,
        max_height=620,
        preferred_size=target_size,
        min_size=MIN_FONT_SIZE,
    )

    block_top = SAFE_CENTER_Y - 120 - total_h // 2
    draw_centered_lines(draw, lines, font, SAFE_CENTER_X, block_top, line_h, COLOR_DARK_BG)
    draw_subtitle_block(draw, str(cena.get("fala", "")), progress, COLOR_DARK_BG)
    return img


def render_prova_documento(
    cena: dict[str, Any],
    t: float,
    duration: float,
    width: int,
    height: int,
) -> Image.Image:
    """Card #161B22 com borda #30363D e marca-texto animado #F5B700 cruzando toda a data."""
    progress = clamp01(t / max(duration, 0.01))
    marker_progress = ease_out_cubic(clamp01((t - 0.35) / 0.90))

    img = Image.new("RGB", (width, height), hex_to_rgb(COLOR_DARK_BG))
    draw = ImageDraw.Draw(img)

    card_left = SAFE_X_MIN + 8
    card_right = SAFE_X_MAX - 8
    card_top = SAFE_CENTER_Y - 300
    card_bottom = SAFE_CENTER_Y + 120
    draw.rounded_rectangle(
        (card_left, card_top, card_right, card_bottom),
        radius=28,
        fill=COLOR_CARD_BG,
        outline=COLOR_CARD_BORDER,
        width=4,
    )

    selo = str(cena.get("selo", "")).upper()
    destaque = str(cena.get("destaque", "")).upper()

    inner_w = (card_right - card_left) - 64
    selo_font, selo_lines, selo_lh, selo_h = fit_text_block(
        draw,
        selo,
        max_width=inner_w,
        max_height=180,
        preferred_size=48,
        min_size=36,
        line_spacing=1.22,
    )
    draw_centered_lines(draw, selo_lines, selo_font, SAFE_CENTER_X, card_top + 56, selo_lh, COLOR_LIGHT)

    dest_font, dest_lines, dest_lh, dest_h = fit_text_block(
        draw,
        destaque,
        max_width=inner_w,
        max_height=160,
        preferred_size=104,
        min_size=72,
    )
    dest_top = card_top + max(180, 56 + selo_h + 44)

    # Marca-texto #F5B700 cruzando toda a largura da data da esquerda para a direita
    for i, line in enumerate(dest_lines):
        line_w, line_actual_h = _text_size(draw, line, dest_font)
        x = SAFE_CENTER_X - line_w // 2
        y = dest_top + i * dest_lh
        pad_x = 18
        pad_y = 12
        full_w = line_w + pad_x * 2
        anim_w = int(full_w * marker_progress)
        if anim_w > 0:
            draw.rounded_rectangle(
                (x - pad_x, y - pad_y, x - pad_x + anim_w, y + line_actual_h + pad_y),
                radius=12,
                fill=COLOR_YELLOW,
            )
        # Texto contrastado sobre o trecho marcado
        text_color = COLOR_DARK_BG if marker_progress > 0.45 else COLOR_LIGHT
        draw.text((x, y), line, font=dest_font, fill=text_color)

    draw_subtitle_block(draw, str(cena.get("fala", "")), progress, COLOR_LIGHT)
    return img


def render_pratica(
    cena: dict[str, Any],
    t: float,
    duration: float,
    width: int,
    height: int,
) -> Image.Image:
    """Fundo #0D1117, texto #F4F6F8 e sublinhado/selo fino #F5B700 só na palavra-chave."""
    progress = clamp01(t / max(duration, 0.01))
    underline_progress = clamp01((t - 0.30) / 0.65)

    img = Image.new("RGB", (width, height), hex_to_rgb(COLOR_DARK_BG))
    draw = ImageDraw.Draw(img)

    texto = str(cena.get("texto", "")).upper()
    palavra_chave = str(cena.get("palavra_chave") or (texto.split()[-1] if texto.split() else ""))

    font, lines, line_h, total_h = fit_text_block(
        draw,
        texto,
        max_width=SAFE_WIDTH - 28,
        max_height=560,
        preferred_size=96,
        min_size=72,
    )

    block_top = SAFE_CENTER_Y - 120 - total_h // 2
    draw_centered_lines(
        draw,
        lines,
        font,
        SAFE_CENTER_X,
        block_top,
        line_h,
        COLOR_LIGHT,
        highlight_word=palavra_chave,
        highlight_color=COLOR_YELLOW,
        highlight_progress=underline_progress,
    )

    draw_subtitle_block(draw, str(cena.get("fala", "")), progress, COLOR_LIGHT)
    return img


def render_cta_final(
    cena: dict[str, Any],
    t: float,
    duration: float,
    width: int,
    height: int,
) -> Image.Image:
    """Card #161B22, texto #F4F6F8 e botão/seta em #00D084 (único uso do verde)."""
    progress = clamp01(t / max(duration, 0.01))
    pulse = 1.0 + 0.03 * math.sin(t * 5.0)

    img = Image.new("RGB", (width, height), hex_to_rgb(COLOR_DARK_BG))
    draw = ImageDraw.Draw(img)

    card_left = SAFE_X_MIN + 12
    card_right = SAFE_X_MAX - 12
    card_top = SAFE_CENTER_Y - 310
    card_bottom = SAFE_CENTER_Y + 130
    draw.rounded_rectangle(
        (card_left, card_top, card_right, card_bottom),
        radius=32,
        fill=COLOR_CARD_BG,
        outline=COLOR_CARD_BORDER,
        width=4,
    )

    texto = str(cena.get("texto", "")).upper()
    subtexto = str(cena.get("subtexto", "LINK NA BIO")).upper()
    inner_w = (card_right - card_left) - 64

    font, lines, line_h, total_h = fit_text_block(
        draw,
        texto,
        max_width=inner_w,
        max_height=220,
        preferred_size=88,
        min_size=72,
    )
    draw_centered_lines(draw, lines, font, SAFE_CENTER_X, card_top + 68, line_h, COLOR_LIGHT)

    # Botão verde exclusivo do CTA final
    btn_w = min(int(inner_w * 0.88 * pulse), inner_w)
    btn_h = 112
    btn_left = SAFE_CENTER_X - btn_w // 2
    btn_right = SAFE_CENTER_X + btn_w // 2
    btn_top = card_bottom - btn_h - 60
    btn_bottom = btn_top + btn_h
    draw.rounded_rectangle(
        (btn_left, btn_top, btn_right, btn_bottom),
        radius=24,
        fill=COLOR_GREEN,
    )

    btn_label = f"{subtexto}  ↓"
    btn_font, btn_lines, btn_lh, btn_total_h = fit_text_block(
        draw,
        btn_label,
        max_width=btn_w - 40,
        max_height=btn_h - 20,
        preferred_size=52,
        min_size=38,
    )
    btn_text_y = btn_top + (btn_h - btn_total_h) // 2
    draw_centered_lines(draw, btn_lines, btn_font, SAFE_CENTER_X, btn_text_y, btn_lh, COLOR_DARK_BG)

    draw_subtitle_block(draw, str(cena.get("fala", "")), progress, COLOR_LIGHT)
    return img


THEME_RENDERERS = {
    "gancho_mito": render_gancho_mito,
    "virada_clara": render_virada_clara,
    "prova_documento": render_prova_documento,
    "pratica": render_pratica,
    "cta_final": render_cta_final,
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
                tema = str(cena.get("tema", "pratica"))
                renderer = THEME_RENDERERS.get(tema)
                if renderer is None:
                    raise ValueError(f"Tema desconhecido no roteiro.json: {tema!r}")
                total_frames = max(1, int(round(duration * fps)))
                for frame_idx in range(total_frames):
                    t = frame_idx / fps
                    frame = renderer(cena, t, duration, width, height)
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
