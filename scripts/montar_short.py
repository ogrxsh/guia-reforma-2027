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

# Margens e limite horizontal seguro para todos os textos (x: 64px–884px, largura máx. 820px)
MARGEM_X = 64
MAX_LARGURA_TEXTO = 820

# Roteiro padrão (3.5s a 9.0s por página para leitura confortável)
ROTEIRO_PADRAO = [
    {
        "tema": "escuro",
        "caderno": "EDIÇÃO EXTRA • TRIBUTOS",
        "cor": "vermelho",
        "manchete": "ESQUEÇA JANEIRO",
        "linha_fina": "Ato Conjunto RFB/CGIBS nº 27 unificou o calendário oficial da Reforma 2027.",
        "destaque_label": "DATA OFICIAL UNIFICADA",
        "destaque_valor": "01/03/2027",
        "legenda": "Não é mais 1º de janeiro. O prazo oficial mudou.",
        "rodape": "Atualizado em 23/12/2026",
        "duracao": 4.8,
    },
    {
        "tema": "claro",
        "caderno": "CALENDÁRIO • 05s A 14s",
        "cor": "verde",
        "manchete": "O que começa em 1º de março",
        "linha_fina": "Ato Conjunto RFB/CGIBS nº 27 (DOU 23/12/2026):",
        "itens_unificados": [
            ("CBS", "Contribuição federal sobre bens e serviços"),
            ("IBS", "Imposto estadual e municipal unificado"),
            ("IS", "Imposto seletivo sobre bens específicos"),
        ],
        "legenda": "Três tributos, uma única data de partida.",
        "rodape": "Card único • CBS, IBS e IS",
        "duracao": 9.0,
    },
    {
        "tema": "claro",
        "caderno": "MITO VS. FATO",
        "cor": "azul",
        "manchete": "PREPARE SEU CADASTRO",
        "linha_fina": "Aluguel PF, MEI e Simples Nacional têm regras próprias de referência e NFS-e em 2027.",
        "destaque_label": "BASE OFICIAL",
        "destaque_valor": "Ato Conjunto nº 27",
        "legenda": "Organize documentos antes de março.",
        "rodape": "Evite erro de planejamento em 2027",
        "duracao": 5.2,
    },
    {
        "tema": "claro",
        "caderno": "MITO VS. FATO",
        "cor": "azul",
        "manchete": "O limite não é mais R$ 240 mil por ano",
        "linha_fina": "A referência atualizada é analisada junto com o critério de 4 ou mais imóveis alugados no CPF.",
        "destaque_label": "REFERÊNCIA ATUALIZADA",
        "destaque_valor": "~R$ 260,5 mil/ano",
        "legenda": "Confira sua faixa real antes de decidir.",
        "rodape": "Guia Reforma 2027 • Sem economês",
        "duracao": 5.5,
    },
    {
        "tema": "escuro",
        "caderno": "SERVIÇO • GRATUITO",
        "cor": "azul",
        "manchete": "Descubra sua faixa em 1 minuto",
        "mockup_cta": True,
        "mockup_label": "SIMULADOR RÁPIDO • 1 MIN",
        "mockup_titulo": "Diagnóstico Gratuito 2027",
        "mockup_itens": ["Aluguel PF", "Autônomo / MEI", "Simples Nacional"],
        "mockup_btn": "Começar agora →",
        "legenda": "Toque no link da bio e faça o teste.",
        "rodape": "Guia Reforma 2027 • Sem cadastro",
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


def largura_texto(draw: ImageDraw.ImageDraw, texto: str, fonte) -> int:
    bbox = draw.textbbox((0, 0), texto, font=fonte)
    return int(bbox[2] - bbox[0])


def quebrar_por_largura(draw: ImageDraw.ImageDraw, texto: str, fonte, max_largura: int) -> list[str]:
    """Quebra palavras garantindo que cada linha caiba em max_largura pixels."""
    palavras = texto.split()
    if not palavras:
        return []
    linhas: list[str] = []
    atual = palavras[0]
    for palavra in palavras[1:]:
        candidato = f"{atual} {palavra}"
        if largura_texto(draw, candidato, fonte) <= max_largura:
            atual = candidato
        else:
            linhas.append(atual)
            atual = palavra
    linhas.append(atual)
    return linhas


def ajustar_texto_largura(
    draw: ImageDraw.ImageDraw,
    texto: str,
    max_largura: int,
    tamanho_inicial: int,
    tamanho_min: int = 20,
    negrito: bool = False,
    serifada: bool = False,
    max_linhas: int = 3,
):
    """Auto-shrink + quebra de linha automática para nunca exceder max_largura (máx. 820px)."""
    tamanho = tamanho_inicial
    while tamanho >= tamanho_min:
        fonte = carregar_fonte(tamanho, negrito=negrito, serifada=serifada)
        linhas = quebrar_por_largura(draw, texto, fonte, max_largura)
        todas_cabem = all(largura_texto(draw, ln, fonte) <= max_largura for ln in linhas)
        if todas_cabem and len(linhas) <= max_linhas:
            return fonte, linhas, tamanho
        tamanho -= 2
    fonte = carregar_fonte(tamanho_min, negrito=negrito, serifada=serifada)
    linhas = quebrar_por_largura(draw, texto, fonte, max_largura)
    return fonte, linhas, tamanho_min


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

    margem_x = MARGEM_X
    x_dir = margem_x + MAX_LARGURA_TEXTO  # 884px
    y_topo = 96

    # 1. Cabeçalho clássico de jornal (Masthead) limitado a x: 64px–884px
    fonte_meta = carregar_fonte(22, negrito=True, serifada=False)
    draw.text((margem_x, y_topo), "BRASIL  •  23 DE DEZEMBRO DE 2026", font=fonte_meta, fill=cor_sub)
    pag_txt = f"PÁG. {indice + 1:02d}/{total:02d}"
    draw.text((x_dir - largura_texto(draw, pag_txt, fonte_meta), y_topo), pag_txt, font=fonte_meta, fill=cor_sub)

    y_topo += 42
    draw.rectangle([margem_x, y_topo, x_dir, y_topo + 4], fill=cor_tinta)
    y_topo += 18

    titulo_jornal = "GUIA REFORMA 2027"
    fonte_jornal, _, _ = ajustar_texto_largura(
        draw, titulo_jornal, MAX_LARGURA_TEXTO, 56, tamanho_min=36, negrito=True, serifada=True, max_linhas=1
    )
    pos_x_j = margem_x + (MAX_LARGURA_TEXTO - largura_texto(draw, titulo_jornal, fonte_jornal)) // 2
    draw.text((pos_x_j, y_topo), titulo_jornal, font=fonte_jornal, fill=cor_tinta)

    y_topo += 84
    draw.rectangle([margem_x, y_topo, x_dir, y_topo + 2], fill=cor_tinta)
    draw.rectangle([margem_x, y_topo + 8, x_dir, y_topo + 12], fill=cor_destaque)

    # 2. Selo do caderno
    y_atual = y_topo + 76
    caderno_txt = slide.get("caderno", "ECONOMIA").upper()
    fonte_caderno, _, _ = ajustar_texto_largura(
        draw, caderno_txt, MAX_LARGURA_TEXTO - 40, 26, tamanho_min=18, negrito=True, serifada=False, max_linhas=1
    )
    bbox_cad = draw.textbbox((0, 0), caderno_txt, font=fonte_caderno)
    cw, ch = bbox_cad[2] - bbox_cad[0], bbox_cad[3] - bbox_cad[1]
    draw.rectangle([margem_x, y_atual, min(x_dir, margem_x + cw + 40), y_atual + ch + 26], fill=cor_destaque)
    draw.text((margem_x + 20, y_atual + 11), caderno_txt, font=fonte_caderno, fill="#FFFFFF")

    y_atual += ch + 68

    # 3. Manchete principal com quebra automática / auto-shrink (máx. 820px)
    fonte_manchete, linhas_manchete, tam_m = ajustar_texto_largura(
        draw, slide["manchete"], MAX_LARGURA_TEXTO, 72, tamanho_min=40, negrito=True, serifada=True, max_linhas=3
    )
    entrelinha_m = int(tam_m * 1.24)
    for linha in linhas_manchete:
        draw.text((margem_x, y_atual), linha, font=fonte_manchete, fill=cor_tinta)
        y_atual += entrelinha_m

    # Linha editorial curta
    y_atual += 24
    draw.rectangle([margem_x, y_atual, margem_x + 150, y_atual + 6], fill=cor_tinta)
    y_atual += 42

    # 4. Linha-fina (subtítulo) com auto-wrap / auto-shrink
    if slide.get("linha_fina"):
        fonte_sub, linhas_sub, tam_s = ajustar_texto_largura(
            draw, slide["linha_fina"], MAX_LARGURA_TEXTO, 38, tamanho_min=24, negrito=False, serifada=False, max_linhas=4
        )
        entrelinha_s = int(tam_s * 1.42)
        for linha in linhas_sub:
            draw.text((margem_x, y_atual), linha, font=fonte_sub, fill=cor_sub)
            y_atual += entrelinha_s

    # 5a. Card único empilhado para CBS, IBS e IS (0:05–0:14)
    if slide.get("itens_unificados"):
        itens = slide["itens_unificados"]
        box_y = max(y_atual + 36, 780)
        pad_x = 42
        inner_w = MAX_LARGURA_TEXTO - pad_x * 2 - 18
        altura_item = 152
        box_h = 60 + len(itens) * altura_item
        draw.rectangle(
            [margem_x, box_y, x_dir, box_y + box_h],
            fill=cor_card,
            outline=cor_tinta,
            width=3,
        )
        draw.rectangle([margem_x, box_y, margem_x + 18, box_y + box_h], fill=cor_destaque)

        item_y = box_y + 38
        for idx_item, (sigla, desc) in enumerate(itens):
            fonte_sigla, _, _ = ajustar_texto_largura(
                draw, sigla, inner_w, 44, tamanho_min=28, negrito=True, serifada=True, max_linhas=1
            )
            draw.text((margem_x + 18 + pad_x, item_y), sigla, font=fonte_sigla, fill=cor_destaque)
            fonte_desc, linhas_d, tam_d = ajustar_texto_largura(
                draw, desc, inner_w, 28, tamanho_min=20, negrito=False, serifada=False, max_linhas=2
            )
            dy = item_y + 52
            for ln in linhas_d:
                draw.text((margem_x + 18 + pad_x, dy), ln, font=fonte_desc, fill=cor_tinta)
                dy += int(tam_d * 1.3)
            if idx_item < len(itens) - 1:
                sep_y = item_y + altura_item - 22
                draw.rectangle([margem_x + 18 + pad_x, sep_y, x_dir - pad_x, sep_y + 2], fill=cor_linha)
            item_y += altura_item

    # 5b. Mockup de celular no CTA (25–28s) com padding horizontal interno maior e fonte menor no selo
    elif slide.get("mockup_cta"):
        phone_w = 560
        phone_h = 620
        phone_x = margem_x + (MAX_LARGURA_TEXTO - phone_w) // 2
        phone_y = max(y_atual + 20, 740)
        draw.rounded_rectangle(
            [phone_x, phone_y, phone_x + phone_w, phone_y + phone_h],
            radius=44,
            fill="#0D1117",
            outline="#4B5563",
            width=6,
        )
        pad_interno = 48
        tela_x1 = phone_x + pad_interno
        tela_x2 = phone_x + phone_w - pad_interno
        tela_w = tela_x2 - tela_x1

        # Notch
        draw.rounded_rectangle(
            [phone_x + phone_w // 2 - 64, phone_y + 22, phone_x + phone_w // 2 + 64, phone_y + 38],
            radius=8,
            fill="#374151",
        )

        # Selo "SIMULADOR RÁPIDO • 1 MIN" com fonte reduzida e auto-shrink para não encostar nas bordas
        label_txt = slide.get("mockup_label", "SIMULADOR RÁPIDO • 1 MIN").upper()
        fonte_lbl_m, _, _ = ajustar_texto_largura(
            draw, label_txt, tela_w - 36, 18, tamanho_min=13, negrito=True, serifada=False, max_linhas=1
        )
        lw = largura_texto(draw, label_txt, fonte_lbl_m)
        pill_y = phone_y + 78
        draw.rounded_rectangle(
            [tela_x1, pill_y, tela_x2, pill_y + 46],
            radius=23,
            fill="#1D4ED8",
        )
        draw.text((tela_x1 + (tela_w - lw) // 2, pill_y + 13), label_txt, font=fonte_lbl_m, fill="#FFFFFF")

        # Título dentro do celular
        titulo_m = slide.get("mockup_titulo", "Diagnóstico Gratuito 2027")
        fonte_tm, linhas_tm, tam_tm = ajustar_texto_largura(
            draw, titulo_m, tela_w, 34, tamanho_min=22, negrito=True, serifada=False, max_linhas=2
        )
        ty = pill_y + 78
        for ln in linhas_tm:
            draw.text((tela_x1, ty), ln, font=fonte_tm, fill="#F4F6F8")
            ty += int(tam_tm * 1.25)

        # Itens rápidos
        ty += 24
        for item_m in slide.get("mockup_itens", []):
            draw.rounded_rectangle([tela_x1, ty, tela_x2, ty + 62], radius=14, fill="#1F2937", outline="#374151", width=2)
            fonte_im, _, _ = ajustar_texto_largura(
                draw, f"✓  {item_m}", tela_w - 36, 23, tamanho_min=16, negrito=False, serifada=False, max_linhas=1
            )
            draw.text((tela_x1 + 18, ty + 18), f"✓  {item_m}", font=fonte_im, fill="#E5E7EB")
            ty += 80

        # Botão do mockup
        btn_txt = slide.get("mockup_btn", "Começar agora →")
        btn_y = phone_y + phone_h - 104
        draw.rounded_rectangle([tela_x1, btn_y, tela_x2, btn_y + 66], radius=16, fill="#2563EB")
        fonte_bm, _, _ = ajustar_texto_largura(
            draw, btn_txt, tela_w - 28, 24, tamanho_min=16, negrito=True, serifada=False, max_linhas=1
        )
        bw = largura_texto(draw, btn_txt, fonte_bm)
        draw.text((tela_x1 + (tela_w - bw) // 2, btn_y + 19), btn_txt, font=fonte_bm, fill="#FFFFFF")

    # 5c. Box padrão de recorte / dado em destaque
    elif slide.get("destaque_valor"):
        box_y = max(y_atual + 72, 1080)
        box_h = 220
        draw.rectangle(
            [margem_x, box_y, x_dir, box_y + box_h],
            fill=cor_card,
            outline=cor_tinta,
            width=3,
        )
        draw.rectangle([margem_x, box_y, margem_x + 18, box_y + box_h], fill=cor_destaque)

        inner_w = MAX_LARGURA_TEXTO - 18 - 88
        lbl_txt = slide.get("destaque_label", "DESTAQUE").upper()
        fonte_lbl, _, _ = ajustar_texto_largura(
            draw, lbl_txt, inner_w, 24, tamanho_min=16, negrito=True, serifada=False, max_linhas=1
        )
        fonte_val, linhas_val, tam_v = ajustar_texto_largura(
            draw, slide["destaque_valor"], inner_w, 60, tamanho_min=30, negrito=True, serifada=True, max_linhas=2
        )
        draw.text((margem_x + 52, box_y + 42), lbl_txt, font=fonte_lbl, fill=cor_sub)
        vy = box_y + 96
        for ln in linhas_val:
            draw.text((margem_x + 52, vy), ln, font=fonte_val, fill=cor_tinta)
            vy += int(tam_v * 1.18)

    # 6. Legenda inferior complementar (não repete o título do card superior)
    if slide.get("legenda"):
        leg_y = 1410
        fonte_leg, linhas_leg, tam_l = ajustar_texto_largura(
            draw, slide["legenda"], MAX_LARGURA_TEXTO - 56, 30, tamanho_min=20, negrito=True, serifada=False, max_linhas=2
        )
        cor_leg_bg = "#111827" if not escuro else "#0D1117"
        leg_h = 34 + len(linhas_leg) * int(tam_l * 1.32)
        draw.rounded_rectangle([margem_x, leg_y, x_dir, leg_y + leg_h], radius=16, fill=cor_leg_bg)
        ly = leg_y + 18
        for ln in linhas_leg:
            lw = largura_texto(draw, ln, fonte_leg)
            draw.text((margem_x + (MAX_LARGURA_TEXTO - lw) // 2, ly), ln, font=fonte_leg, fill="#F4F6F8")
            ly += int(tam_l * 1.32)

    # 7. Rodapé de jornal limitado a x: 64px–884px
    y_rodape = 1580
    draw.rectangle([margem_x, y_rodape, x_dir, y_rodape + 2], fill=cor_linha)
    dica_txt = "Vire a página →" if indice < total - 1 else "Leia no link da bio"
    rodape_txt = slide.get("rodape", "Guia Reforma 2027")
    fonte_rodape = carregar_fonte(24, negrito=True, serifada=False)
    dica_w = largura_texto(draw, dica_txt, fonte_rodape)
    rodape_max_w = MAX_LARGURA_TEXTO - dica_w - 28
    fonte_rodape_esq, _, _ = ajustar_texto_largura(
        draw, rodape_txt, rodape_max_w, 24, tamanho_min=16, negrito=True, serifada=False, max_linhas=1
    )
    draw.text((margem_x, y_rodape + 24), rodape_txt, font=fonte_rodape_esq, fill=cor_destaque)
    draw.text((x_dir - dica_w, y_rodape + 24), dica_txt, font=fonte_rodape, fill=cor_sub)

    img.save(saida_png, "PNG")


def gerar_voz_edge_tts(
    slides: list[dict],
    saida_mp3: str = "narracao_edge_tts.mp3",
    voz: str = "pt-BR-AntonioNeural",
    taxa: str = "+15%",
) -> str | None:
    """Gera áudio de teste gratuito via edge-tts (pt-BR, ~1.15x) sem exigir ElevenLabs."""
    try:
        import asyncio
        import edge_tts
    except ImportError:
        print("edge-tts não instalado (opcional). Instale com: pip install edge-tts")
        return None

    partes = []
    for slide in slides:
        texto = slide.get("narracao") or slide.get("legenda") or slide.get("manchete", "")
        if texto:
            partes.append(texto.strip())
    roteiro_falado = " ".join(partes).strip()
    if not roteiro_falado:
        return None

    async def _salvar():
        comunicador = edge_tts.Communicate(roteiro_falado, voice=voz, rate=taxa)
        await comunicador.save(saida_mp3)

    asyncio.run(_salvar())
    return saida_mp3 if os.path.exists(saida_mp3) else None


def montar_video(roteiro_path: str = "roteiro.json", audio_path: str | None = None, saida_mp4: str = "short_reforma_2027.mp4"):
    if os.path.exists(roteiro_path):
        with open(roteiro_path, "r", encoding="utf-8") as f:
            slides = json.load(f)
    else:
        slides = ROTEIRO_PADRAO

    if not audio_path and os.getenv("USAR_EDGE_TTS", "").lower() in {"1", "true", "sim", "yes"}:
        audio_path = gerar_voz_edge_tts(
            slides,
            voz=os.getenv("EDGE_TTS_VOZ", "pt-BR-AntonioNeural"),
            taxa=os.getenv("EDGE_TTS_RATE", "+15%"),
        )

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
    print(f"Vídeo v3.1 (Jornal Folheado) gerado com sucesso: {saida_mp4}")


if __name__ == "__main__":
    audio = "narracao.mp3" if os.path.exists("narracao.mp3") else None
    montar_video(audio_path=audio)
