import json
import os
import subprocess
import textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

# Resolução vertical (Shorts / Reels / TikTok)
LARGURA, ALTURA = 1080, 1920

# Paleta editorial do Guia Reforma 2027
COR_FUNDO = "#F8FAFC"
COR_CARD = "#FFFFFF"
COR_TEXTO = "#0F172A"
COR_SUBTEXTO = "#475569"
COR_BORDA = "#E2E8F0"
COR_VERMELHO = "#DC2626"
COR_VERDE = "#16A34A"
COR_AZUL = "#2563EB"

DESTAQUES = {
    "vermelho": COR_VERMELHO,
    "verde": COR_VERDE,
    "azul": COR_AZUL,
}

# Roteiro padrão (você pode sobrescrever criando um roteiro.json)
ROTEIRO_PADRAO = [
    {
        "tag": "ALERTA • REFORMA 2027",
        "cor_tag": "vermelho",
        "titulo": "Aluga imóvel no CPF? Cuidado com duas datas",
        "texto": "Muita gente ainda acha que o limite é R$ 240 mil e que tudo foi adiado. Não é bem assim.",
        "rodape": "Guia Reforma 2027 • Atualizado em 22/12/2026",
        "duracao": 4.5,
    },
    {
        "tag": "DATA MANTIDA",
        "cor_tag": "vermelho",
        "titulo": "1º de janeiro de 2027: NFS-e de locação",
        "texto": "Mesmo com o adiamento de outros tributos, a NFS-e de locação continua prevista para janeiro.",
        "rodape": "Arraste ou veja o próximo passo",
        "duracao": 4.5,
    },
    {
        "tag": "ADIAMENTO STF",
        "cor_tag": "verde",
        "titulo": "1º de março de 2027: CBS / IBS / IS",
        "texto": "A cobrança foi adiada para março por decisão do STF, ainda pendente de referendo.",
        "rodape": "Fonte verificada em 22/12/2026",
        "duracao": 4.5,
    },
    {
        "tag": "CORREÇÃO DE MITO",
        "cor_tag": "azul",
        "titulo": "O limite não é mais R$ 240 mil",
        "texto": "A referência atualizada é de ~R$ 260,5 mil/ano, analisada junto com o critério de 4 ou mais imóveis.",
        "rodape": "Faça seu diagnóstico em 1 minuto",
        "duracao": 5.0,
    },
    {
        "tag": "DIAGNÓSTICO GRATUITO",
        "cor_tag": "azul",
        "titulo": "Descubra seu risco agora mesmo",
        "texto": "Quiz rápido para Aluguel PF, Autônomo/MEI e Simples Nacional. Sem cadastro e direto no navegador.",
        "rodape": "Link na bio • ogrxsh.github.io/guia-reforma-2027",
        "duracao": 4.5,
    },
]


def carregar_fonte(tamanho: int, negrito: bool = False):
    caminhos = (
        [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/system/fonts/Roboto-Bold.ttf",
            "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
        ]
        if negrito
        else [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/system/fonts/Roboto-Regular.ttf",
            "/usr/share/fonts/TTF/DejaVuSans.ttf",
        ]
    )
    for caminho in caminhos:
        if os.path.exists(caminho):
            return ImageFont.truetype(caminho, tamanho)
    return ImageFont.load_default()


def desenhar_slide(slide: dict, indice: int, total: int, saida_png: Path):
    img = Image.new("RGB", (LARGURA, ALTURA), COR_FUNDO)
    draw = ImageDraw.Draw(img)

    # Barra de progresso no topo
    margem_x = 80
    largura_barra = LARGURA - 2 * margem_x
    progresso = (indice + 1) / total
    draw.rounded_rectangle(
        [margem_x, 120, margem_x + largura_barra, 138],
        radius=9,
        fill=COR_BORDA,
    )
    draw.rounded_rectangle(
        [margem_x, 120, margem_x + int(largura_barra * progresso), 138],
        radius=9,
        fill=DESTAQUES.get(slide.get("cor_tag", "azul"), COR_AZUL),
    )

    # Card central
    card_top = 340
    card_bottom = 1520
    draw.rounded_rectangle(
        [margem_x, card_top, LARGURA - margem_x, card_bottom],
        radius=42,
        fill=COR_CARD,
        outline=COR_BORDA,
        width=4,
    )

    # Tag superior
    cor_destaque = DESTAQUES.get(slide.get("cor_tag", "azul"), COR_AZUL)
    fonte_tag = carregar_fonte(34, negrito=True)
    tag_texto = slide["tag"].upper()
    bbox_tag = draw.textbbox((0, 0), tag_texto, font=fonte_tag)
    tag_w = bbox_tag[2] - bbox_tag[0]
    tag_h = bbox_tag[3] - bbox_tag[1]
    tag_x, tag_y = margem_x + 60, card_top + 80
    draw.rounded_rectangle(
        [tag_x, tag_y, tag_x + tag_w + 56, tag_y + tag_h + 36],
        radius=20,
        fill=cor_destaque,
    )
    draw.text((tag_x + 28, tag_y + 15), tag_texto, font=fonte_tag, fill="#FFFFFF")

    # Título
    fonte_titulo = carregar_fonte(74, negrito=True)
    linhas_titulo = textwrap.wrap(slide["titulo"], width=18)
    y = tag_y + tag_h + 110
    for linha in linhas_titulo:
        draw.text((margem_x + 60, y), linha, font=fonte_titulo, fill=COR_TEXTO)
        y += 92

    # Texto principal
    fonte_texto = carregar_fonte(46, negrito=False)
    linhas_texto = textwrap.wrap(slide["texto"], width=28)
    y += 50
    for linha in linhas_texto:
        draw.text((margem_x + 60, y), linha, font=fonte_texto, fill=COR_SUBTEXTO)
        y += 68

    # Rodapé dentro do card
    fonte_rodape = carregar_fonte(32, negrito=True)
    draw.line(
        [margem_x + 60, card_bottom - 140, LARGURA - margem_x - 60, card_bottom - 140],
        fill=COR_BORDA,
        width=3,
    )
    draw.text(
        (margem_x + 60, card_bottom - 100),
        slide.get("rodape", "Guia Reforma 2027"),
        font=fonte_rodape,
        fill=cor_destaque,
    )

    img.save(saida_png, "PNG")


def montar_video(roteiro_path: str = "roteiro.json", audio_path: str | None = None, saida_mp4: str = "short_reforma_2027.mp4"):
    if os.path.exists(roteiro_path):
        with open(roteiro_path, "r", encoding="utf-8") as f:
            slides = json.load(f)
    else:
        slides = ROTEIRO_PADRAO

    pasta_tmp = Path("tmp_short")
    pasta_tmp.mkdir(exist_ok=True)

    lista_concat = pasta_tmp / "frames.txt"
    linhas_concat = []

    for i, slide in enumerate(slides):
        png = pasta_tmp / f"slide_{i:02d}.png"
        desenhar_slide(slide, i, len(slides), png)
        duracao = float(slide.get("duracao", 4.5))
        linhas_concat.append(f"file '{png.resolve()}'\nduration {duracao:.2f}\n")

    # FFmpeg exige repetir o último arquivo para respeitar a duração final
    ultimo_png = pasta_tmp / f"slide_{len(slides)-1:02d}.png"
    linhas_concat.append(f"file '{ultimo_png.resolve()}'\n")
    lista_concat.write_text("".join(linhas_concat), encoding="utf-8")

    cmd = [
        "ffmpeg",
        "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", str(lista_concat),
    ]

    if audio_path and os.path.exists(audio_path):
        cmd += ["-i", audio_path, "-shortest"]

    cmd += [
        "-vsync", "vfr",
        "-pix_fmt", "yuv420p",
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "23",
        saida_mp4,
    ]

    subprocess.run(cmd, check=True)
    print(f"Vídeo gerado com sucesso: {saida_mp4}")


if __name__ == "__main__":
    audio = "narracao.mp3" if os.path.exists("narracao.mp3") else None
    montar_video(audio_path=audio)
