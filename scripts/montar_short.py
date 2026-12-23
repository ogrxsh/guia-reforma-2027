import json
import os
import random
import subprocess
import textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

# Resolução vertical (Shorts / Reels / TikTok)
LARGURA, ALTURA = 1080, 1920
FPS = 30
TRANSICAO_DUR = 0.45

# Paleta Jornal Impresso / Editorial Econômico
COR_PAPEL = "#F4F1EA"
COR_PAPEL_ESCURO = "#1A1F29"
COR_CARD_PAPEL = "#FFFFFF"
COR_TINTA = "#111827"
COR_TINTA_CLARA = "#F4F1EA"
COR_SUB = "#374151"
COR_SUB_CLARA = "#D1D5DB"
COR_LINHA = "#9CA3AF"
COR_LINHA_CLARA = "#4B5563"

COR_VERMELHO = "#B91C1C"
COR_VERDE = "#15803D"
COR_AZUL = "#1D4ED8"

DESTAQUES = {
    "vermelho": COR_VERMELHO,
    "verde": COR_VERDE,
    "azul": COR_AZUL,
}

# Roteiro padrão (3.5s a 4.0s por página para leitura confortável)
ROTEIRO_PADRAO = [
    {
        "tema": "escuro",
        "caderno": "EDIÇÃO EXTRA • TRIBUTOS",
        "cor": "vermelho",
        "manchete": "Aluga imóvel no CPF? Cuidado com duas datas",
        "linha_fina": "Muita gente ainda acha que o limite é R$ 240 mil e que tudo foi adiado. Não é bem assim.",
        "destaque_label": "STATUS DA EDIÇÃO",
        "destaque_valor": "2 datas em vigor",
        "rodape": "Atualizado em 22/12/2026",
        "duracao": 3.8,
    },
    {
        "tema": "claro",
        "caderno": "CALENDÁRIO • URGENTE",
        "cor": "vermelho",
        "manchete": "1º de janeiro de 2027: NFS-e de locação",
        "linha_fina": "Mesmo com o adiamento de outros tributos, a emissão da NFS-e de locação segue prevista para janeiro.",
        "destaque_label": "OBRIGAÇÃO IMEDIATA",
        "destaque_valor": "01/01/2027",
        "rodape": "Organize seu cadastro antes da virada",
        "duracao": 3.8,
    },
    {
        "tema": "claro",
        "caderno": "DECISÃO DO STF",
        "cor": "verde",
        "manchete": "1º de março de 2027: CBS/IBS/IS",
        "linha_fina": "A cobrança foi adiada para março por decisão do STF, ainda pendente de referendo.",
        "destaque_label": "NOVO PRAZO DE COBRANÇA",
        "destaque_valor": "01/03/2027",
        "rodape": "Fonte verificada em 22/12/2026",
        "duracao": 3.8,
    },
    {
        "tema": "claro",
        "caderno": "MITO VS. FATO",
        "cor": "azul",
        "manchete": "O limite não é mais R$ 240 mil por ano",
        "linha_fina": "A referência atualizada é analisada junto com o critério de 4 ou mais imóveis alugados no CPF.",
        "destaque_label": "REFERÊNCIA ATUALIZADA",
        "destaque_valor": "~R$ 260,5 mil/ano",
        "rodape": "Evite erro de planejamento em 2027",
        "duracao": 3.8,
    },
    {
        "tema": "escuro",
        "caderno": "SERVIÇO • GRATUITO",
        "cor": "azul",
        "manchete": "Descubra sua faixa de risco em 1 minuto",
        "linha_fina": "Diagnóstico rápido para Aluguel PF, Autônomo/MEI e Simples Nacional. Sem cadastro e direto no aparelho.",
        "destaque_label": "ACESSE A FERRAMENTA",
        "destaque_valor": "Link na bio",
        "rodape": "Guia Reforma 2027 • Sem economês",
        "duracao": 3.5,
    },
]


def carregar_fonte(tamanho: int, negrito: bool = False, serifada: bool = False):
    if serifada:
        caminhos = (
            [
                "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
                "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
                "/usr/share/fonts/TTF/DejaVuSerif-Bold.ttf",
            ]
            if negrito
            else [
                "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
                "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf",
                "/usr/share/fonts/TTF/DejaVuSerif.ttf",
            ]
        )
    else:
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


def aplicar_textura_papel(draw: ImageDraw.ImageDraw, escuro: bool):
    """Adiciona textura sutil de papel-jornal e sombra de lombada esquerda."""
    rng = random.Random(42)
    cor_ponto = "#252C3B" if escuro else "#E7E2D5"
    for _ in range(1800):
        x = rng.randint(0, LARGURA - 1)
        y = rng.randint(0, ALTURA - 1)
        draw.point((x, y), fill=cor_ponto)

    # Sombra de dobra/lombada na borda esquerda (efeito jornal dobrado)
    for i in range(42):
        intensidade = int(20 * (1 - i / 42))
        if escuro:
            cor_sombra = (max(0, 10 - i // 6), max(0, 12 - i // 6), max(0, 18 - i // 6))
        else:
            cor_sombra = (244 - intensidade, 241 - intensidade, 234 - intensidade)
        draw.line([(i, 0), (i, ALTURA)], fill=cor_sombra, width=1)


def desenhar_slide(slide: dict, indice: int, total: int, saida_png: Path):
    escuro = slide.get("tema") == "escuro"

    cor_fundo = COR_PAPEL_ESCURO if escuro else COR_PAPEL
    cor_tinta = COR_TINTA_CLARA if escuro else COR_TINTA
    cor_sub = COR_SUB_CLARA if escuro else COR_SUB
    cor_linha = COR_LINHA_CLARA if escuro else COR_LINHA
    cor_destaque = DESTAQUES.get(slide.get("cor", "azul"), COR_AZUL)
    cor_card = "#242B38" if escuro else COR_CARD_PAPEL

    img = Image.new("RGB", (LARGURA, ALTURA), cor_fundo)
    draw = ImageDraw.Draw(img)

    # Textura de papel + lombada
    aplicar_textura_papel(draw, escuro)

    margem_x = 84
    y_topo = 96

    # 1. Cabeçalho clássico de jornal (Masthead)
    fonte_meta = carregar_fonte(22, negrito=True, serifada=False)
    draw.text((margem_x, y_topo), "BRASIL  •  22 DE DEZEMBRO DE 2026", font=fonte_meta, fill=cor_sub)
    pag_txt = f"PÁG. {indice + 1:02d}/{total:02d}"
    bbox_pag = draw.textbbox((0, 0), pag_txt, font=fonte_meta)
    draw.text((LARGURA - margem_x - (bbox_pag[2] - bbox_pag[0]), y_topo), pag_txt, font=fonte_meta, fill=cor_sub)

    y_topo += 42
    draw.rectangle([margem_x, y_topo, LARGURA - margem_x, y_topo + 4], fill=cor_tinta)
    y_topo += 18

    fonte_jornal = carregar_fonte(58, negrito=True, serifada=True)
    titulo_jornal = "GUIA REFORMA 2027"
    bbox_j = draw.textbbox((0, 0), titulo_jornal, font=fonte_jornal)
    pos_x_j = (LARGURA - (bbox_j[2] - bbox_j[0])) // 2
    draw.text((pos_x_j, y_topo), titulo_jornal, font=fonte_jornal, fill=cor_tinta)

    y_topo += 84
    draw.rectangle([margem_x, y_topo, LARGURA - margem_x, y_topo + 2], fill=cor_tinta)
    draw.rectangle([margem_x, y_topo + 8, LARGURA - margem_x, y_topo + 12], fill=cor_destaque)

    # 2. Selo do caderno
    y_atual = y_topo + 92
    fonte_caderno = carregar_fonte(28, negrito=True, serifada=False)
    caderno_txt = slide.get("caderno", "ECONOMIA").upper()
    bbox_cad = draw.textbbox((0, 0), caderno_txt, font=fonte_caderno)
    cw, ch = bbox_cad[2] - bbox_cad[0], bbox_cad[3] - bbox_cad[1]
    draw.rectangle([margem_x, y_atual, margem_x + cw + 40, y_atual + ch + 26], fill=cor_destaque)
    draw.text((margem_x + 20, y_atual + 11), caderno_txt, font=fonte_caderno, fill="#FFFFFF")

    y_atual += ch + 76

    # 3. Manchete principal (serifada de jornal)
    fonte_manchete = carregar_fonte(76, negrito=True, serifada=True)
    for linha in textwrap.wrap(slide["manchete"], width=17):
        draw.text((margem_x, y_atual), linha, font=fonte_manchete, fill=cor_tinta)
        y_atual += 96

    # Linha editorial curta
    y_atual += 28
    draw.rectangle([margem_x, y_atual, margem_x + 150, y_atual + 6], fill=cor_tinta)
    y_atual += 52

    # 4. Linha-fina (subtítulo)
    fonte_sub = carregar_fonte(42, negrito=False, serifada=False)
    for linha in textwrap.wrap(slide["linha_fina"], width=29):
        draw.text((margem_x, y_atual), linha, font=fonte_sub, fill=cor_sub)
        y_atual += 64

    # 5. Box de recorte / dado em destaque
    if slide.get("destaque_valor"):
        box_y = max(y_atual + 86, 1180)
        box_h = 220
        draw.rectangle(
            [margem_x, box_y, LARGURA - margem_x, box_y + box_h],
            fill=cor_card,
            outline=cor_tinta,
            width=3,
        )
        draw.rectangle([margem_x, box_y, margem_x + 18, box_y + box_h], fill=cor_destaque)

        fonte_lbl = carregar_fonte(26, negrito=True, serifada=False)
        fonte_val = carregar_fonte(66, negrito=True, serifada=True)
        draw.text(
            (margem_x + 52, box_y + 42),
            slide.get("destaque_label", "DESTAQUE").upper(),
            font=fonte_lbl,
            fill=cor_sub,
        )
        draw.text(
            (margem_x + 52, box_y + 98),
            slide["destaque_valor"],
            font=fonte_val,
            fill=cor_tinta,
        )

    # 6. Rodapé de jornal
    y_rodape = 1560
    draw.rectangle([margem_x, y_rodape, LARGURA - margem_x, y_rodape + 2], fill=cor_linha)
    fonte_rodape = carregar_fonte(26, negrito=True, serifada=False)
    draw.text((margem_x, y_rodape + 24), slide.get("rodape", "Guia Reforma 2027"), font=fonte_rodape, fill=cor_destaque)

    dica_txt = "Vire a página →" if indice < total - 1 else "Leia no link da bio"
    bbox_d = draw.textbbox((0, 0), dica_txt, font=fonte_rodape)
    draw.text((LARGURA - margem_x - (bbox_d[2] - bbox_d[0]), y_rodape + 24), dica_txt, font=fonte_rodape, fill=cor_sub)

    img.save(saida_png, "PNG")


def montar_video(roteiro_path: str = "roteiro.json", audio_path: str | None = None, saida_mp4: str = "short_reforma_2027.mp4"):
    if os.path.exists(roteiro_path):
        with open(roteiro_path, "r", encoding="utf-8") as f:
            slides = json.load(f)
    else:
        slides = ROTEIRO_PADRAO

    pasta_tmp = Path("tmp_short")
    pasta_tmp.mkdir(exist_ok=True)

    inputs = []
    duracoes = []

    for i, slide in enumerate(slides):
        png = pasta_tmp / f"slide_{i:02d}.png"
        desenhar_slide(slide, i, len(slides), png)
        dur = float(slide.get("duracao", 3.8))
        duracoes.append(dur)
        inputs += ["-loop", "1", "-t", f"{dur:.2f}", "-i", str(png)]

    # Constrói cadeia xfade (efeito de virar página para a esquerda)
    filtros = []
    for i in range(len(slides)):
        filtros.append(f"[{i}:v]fps={FPS},format=yuv420p,setpts=PTS-STARTPTS[v{i}]")

    offset = 0.0
    atual = "v0"
    for i in range(1, len(slides)):
        offset += duracoes[i - 1] - TRANSICAO_DUR
        proximo = f"v{i}"
        saida_xf = f"xf{i}"
        filtros.append(
            f"[{atual}][{proximo}]xfade=transition=slideleft:duration={TRANSICAO_DUR}:offset={offset:.2f}[{saida_xf}]"
        )
        atual = saida_xf

    filter_complex = ";".join(filtros)

    cmd = ["ffmpeg", "-y"] + inputs
    if audio_path and os.path.exists(audio_path):
        cmd += ["-i", audio_path]

    cmd += [
        "-filter_complex", filter_complex,
        "-map", f"[{atual}]",
    ]

    if audio_path and os.path.exists(audio_path):
        cmd += ["-map", f"{len(slides)}:a", "-shortest"]

    cmd += [
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-preset", "fast",
        "-crf", "22",
        "-movflags", "+faststart",
        saida_mp4,
    ]

    subprocess.run(cmd, check=True)
    print(f"Vídeo v3.0 (Jornal Folheado) gerado com sucesso: {saida_mp4}")


if __name__ == "__main__":
    audio = "narracao.mp3" if os.path.exists("narracao.mp3") else None
    montar_video(audio_path=audio)
