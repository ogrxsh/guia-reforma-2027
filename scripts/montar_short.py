import json
import os
import subprocess
import textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

# Resolução vertical (Shorts / Reels / TikTok)
LARGURA, ALTURA = 1080, 1920
FPS = 30

# Paleta Editorial / Jornal Digital
COR_FUNDO_CLARO = "#F8FAFC"
COR_FUNDO_ESCURO = "#0F172A"
COR_CARD_CLARO = "#FFFFFF"
COR_CARD_ESCURO = "#1E293B"
COR_TINTA_CLARO = "#0F172A"
COR_TINTA_ESCURO = "#F8FAFC"
COR_SUB_CLARO = "#334155"
COR_SUB_ESCURO = "#CBD5E1"
COR_LINHA_CLARA = "#CBD5E1"
COR_LINHA_ESCURA = "#334155"
COR_GRADE_CLARA = "#E2E8F0"
COR_GRADE_ESCURA = "#1E293B"

COR_VERMELHO = "#DC2626"
COR_VERDE = "#16A34A"
COR_AZUL = "#2563EB"

DESTAQUES = {
    "vermelho": COR_VERMELHO,
    "verde": COR_VERDE,
    "azul": COR_AZUL,
}

# Roteiro padrão (tempos mais dinâmicos: 3.0s a 3.5s)
ROTEIRO_PADRAO = [
    {
        "tema": "escuro",
        "editoria": "PLANTÃO TRIBUTÁRIO",
        "cor": "vermelho",
        "marca_dagua": "27",
        "manchete": "Aluga imóvel no CPF? Cuidado com duas datas",
        "linha_fina": "Muita gente ainda acha que o limite é R$ 240 mil e que tudo foi adiado. Não é bem assim.",
        "destaque_label": "STATUS ATUAL",
        "destaque_valor": "2 datas em vigor",
        "rodape": "Atualizado em 22/12/2026",
        "ticker": "REFORMA TRIBUTÁRIA 2027 • DADOS OFICIAIS",
        "duracao": 3.5,
    },
    {
        "tema": "claro",
        "editoria": "DATA MANTIDA • URGENTE",
        "cor": "vermelho",
        "marca_dagua": "01",
        "manchete": "1º de janeiro de 2027: NFS-e de locação",
        "linha_fina": "Mesmo com o adiamento de outros tributos, a emissão da NFS-e de locação segue prevista para janeiro.",
        "destaque_label": "OBRIGAÇÃO IMEDIATA",
        "destaque_valor": "01/01/2027",
        "rodape": "Organize seu cadastro antes da virada",
        "ticker": "LOCAÇÃO PF • ATENÇÃO AO CALENDÁRIO",
        "duracao": 3.5,
    },
    {
        "tema": "claro",
        "editoria": "DECISÃO DO STF",
        "cor": "verde",
        "marca_dagua": "02",
        "manchete": "1º de março de 2027: CBS/IBS/IS",
        "linha_fina": "A cobrança foi adiada para março por decisão do STF, ainda pendente de referendo.",
        "destaque_label": "NOVO PRAZO DE COBRANÇA",
        "destaque_valor": "01/03/2027",
        "rodape": "Fonte verificada em 22/12/2026",
        "ticker": "ADIAMENTO PENDENTE DE REFERENDO NO STF",
        "duracao": 3.5,
    },
    {
        "tema": "claro",
        "editoria": "MITO VS. FATO",
        "cor": "azul",
        "marca_dagua": "03",
        "manchete": "O limite não é mais R$ 240 mil por ano",
        "linha_fina": "A referência atualizada é analisada junto com o critério de 4 ou mais imóveis alugados no CPF.",
        "destaque_label": "REFERÊNCIA ATUALIZADA",
        "destaque_valor": "~R$ 260,5 mil/ano",
        "rodape": "Evite erro de planejamento em 2027",
        "ticker": "CORREÇÃO OFICIAL • LOCAÇÃO PESSOA FÍSICA",
        "duracao": 3.5,
    },
    {
        "tema": "escuro",
        "editoria": "DIAGNÓSTICO GRATUITO",
        "cor": "azul",
        "marca_dagua": "GO",
        "manchete": "Descubra sua faixa de risco em 1 minuto",
        "linha_fina": "Quiz rápido para Aluguel PF, Autônomo/MEI e Simples Nacional. Sem cadastro e direto no aparelho.",
        "destaque_label": "ACESSE AGORA",
        "destaque_valor": "Link na bio",
        "rodape": "Guia Reforma 2027 • Sem economês",
        "ticker": "DIAGNÓSTICO 100% GRATUITO E PRIVADO",
        "duracao": 3.0,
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
    escuro = slide.get("tema") == "escuro"

    cor_fundo = COR_FUNDO_ESCURO if escuro else COR_FUNDO_CLARO
    cor_card = COR_CARD_ESCURO if escuro else COR_CARD_CLARO
    cor_tinta = COR_TINTA_ESCURO if escuro else COR_TINTA_CLARO
    cor_sub = COR_SUB_ESCURO if escuro else COR_SUB_CLARO
    cor_linha = COR_LINHA_ESCURA if escuro else COR_LINHA_CLARA
    cor_grade = COR_GRADE_ESCURA if escuro else COR_GRADE_CLARA
    cor_destaque = DESTAQUES.get(slide.get("cor", "azul"), COR_AZUL)

    img = Image.new("RGB", (LARGURA, ALTURA), cor_fundo)
    draw = ImageDraw.Draw(img)

    # 0. Grade editorial sutil de fundo
    for x in range(0, LARGURA, 90):
        draw.line([(x, 0), (x, ALTURA)], fill=cor_grade, width=1)
    for y in range(0, ALTURA, 90):
        draw.line([(0, y), (LARGURA, y)], fill=cor_grade, width=1)

    # Número/sigla gigante em marca d'água no canto superior direito
    marca = str(slide.get("marca_dagua", f"{indice + 1:02d}"))
    fonte_marca = carregar_fonte(420, negrito=True)
    cor_marca = "#162033" if escuro else "#EBF0F5"
    bbox_m = draw.textbbox((0, 0), marca, font=fonte_marca)
    draw.text(
        (LARGURA - (bbox_m[2] - bbox_m[0]) - 20, 150),
        marca,
        font=fonte_marca,
        fill=cor_marca,
    )

    margem_x = 76

    # 1. Barra de progresso no topo
    progresso = (indice + 1) / total
    draw.rectangle([0, 0, LARGURA, 18], fill=cor_linha)
    draw.rectangle([0, 0, int(LARGURA * progresso), 18], fill=cor_destaque)

    # 2. Cabeçalho do jornal (Masthead)
    fonte_masthead = carregar_fonte(34, negrito=True)
    fonte_meta = carregar_fonte(24, negrito=False)
    y_topo = 100
    draw.text((margem_x, y_topo), "GUIA REFORMA 2027", font=fonte_masthead, fill=cor_tinta)

    pagina_txt = f"EDIÇÃO DIGITAL  •  {indice + 1:02d}/{total:02d}"
    bbox_pag = draw.textbbox((0, 0), pagina_txt, font=fonte_meta)
    draw.text(
        (LARGURA - margem_x - (bbox_pag[2] - bbox_pag[0]), y_topo + 6),
        pagina_txt,
        font=fonte_meta,
        fill=cor_sub,
    )

    draw.rectangle([margem_x, y_topo + 58, LARGURA - margem_x, y_topo + 64], fill=cor_tinta)
    draw.rectangle([margem_x, y_topo + 72, LARGURA - margem_x, y_topo + 74], fill=cor_linha)

    # 3. Corpo principal
    y_atual = 290

    fonte_editoria = carregar_fonte(30, negrito=True)
    editoria_txt = slide.get("editoria", "REFORMA 2027").upper()
    bbox_ed = draw.textbbox((0, 0), editoria_txt, font=fonte_editoria)
    ed_w = bbox_ed[2] - bbox_ed[0]
    ed_h = bbox_ed[3] - bbox_ed[1]
    draw.rectangle(
        [margem_x, y_atual, margem_x + ed_w + 44, y_atual + ed_h + 28],
        fill=cor_destaque,
    )
    draw.text((margem_x + 22, y_atual + 12), editoria_txt, font=fonte_editoria, fill="#FFFFFF")

    y_atual += ed_h + 84

    fonte_manchete = carregar_fonte(76, negrito=True)
    for linha in textwrap.wrap(slide["manchete"], width=18):
        draw.text((margem_x, y_atual), linha, font=fonte_manchete, fill=cor_tinta)
        y_atual += 94

    y_atual += 28
    draw.rectangle([margem_x, y_atual, margem_x + 140, y_atual + 8], fill=cor_destaque)
    y_atual += 52

    fonte_linha_fina = carregar_fonte(44, negrito=False)
    for linha in textwrap.wrap(slide["linha_fina"], width=30):
        draw.text((margem_x, y_atual), linha, font=fonte_linha_fina, fill=cor_sub)
        y_atual += 66

    # 4. Caixa de dado em destaque
    if slide.get("destaque_valor"):
        box_y = max(y_atual + 80, 1140)
        box_h = 210
        draw.rectangle(
            [margem_x, box_y, LARGURA - margem_x, box_y + box_h],
            fill=cor_card,
            outline=cor_linha,
            width=3,
        )
        draw.rectangle([margem_x, box_y, margem_x + 16, box_y + box_h], fill=cor_destaque)

        fonte_lbl = carregar_fonte(26, negrito=True)
        fonte_val = carregar_fonte(64, negrito=True)
        draw.text(
            (margem_x + 50, box_y + 42),
            slide.get("destaque_label", "DESTAQUE").upper(),
            font=fonte_lbl,
            fill=cor_sub,
        )
        draw.text(
            (margem_x + 50, box_y + 94),
            slide["destaque_valor"],
            font=fonte_val,
            fill=cor_tinta,
        )

    # 5. Rodapé + Ticker inferior
    fonte_rodape = carregar_fonte(26, negrito=True)
    y_rodape = 1520
    draw.line([margem_x, y_rodape, LARGURA - margem_x, y_rodape], fill=cor_linha, width=2)
    draw.text(
        (margem_x, y_rodape + 26),
        slide.get("rodape", "Guia Reforma 2027"),
        font=fonte_rodape,
        fill=cor_destaque,
    )

    ticker_y = 1620
    ticker_h = 74
    cor_ticker_bg = cor_destaque if escuro else COR_TINTA_CLARO
    draw.rectangle([0, ticker_y, LARGURA, ticker_y + ticker_h], fill=cor_ticker_bg)
    fonte_ticker = carregar_fonte(24, negrito=True)
    ticker_txt = slide.get("ticker", "GUIA REFORMA 2027 • INFORMAÇÃO VERIFICADA").upper()
    draw.text((margem_x, ticker_y + 23), ticker_txt, font=fonte_ticker, fill="#FFFFFF")

    img.save(saida_png, "PNG")


def gerar_clipe_animado(png_path: Path, duracao: float, mp4_path: Path):
    """Cria um clipe curto com zoom suave (Ken Burns) + fade in/out rápido."""
    frames = int(duracao * FPS)
    fade_out_start = max(0.1, duracao - 0.25)

    vf = (
        f"zoompan=z='min(zoom+0.0009,1.06)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
        f"d={frames}:s={LARGURA}x{ALTURA}:fps={FPS},"
        f"fade=t=in:st=0:d=0.2,fade=t=out:st={fade_out_start:.2f}:d=0.25"
    )

    cmd = [
        "ffmpeg",
        "-y",
        "-loop", "1",
        "-i", str(png_path),
        "-vf", vf,
        "-t", f"{duracao:.2f}",
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-preset", "fast",
        "-crf", "22",
        str(mp4_path),
    ]
    subprocess.run(cmd, check=True)


def montar_video(roteiro_path: str = "roteiro.json", audio_path: str | None = None, saida_mp4: str = "short_reforma_2027.mp4"):
    if os.path.exists(roteiro_path):
        with open(roteiro_path, "r", encoding="utf-8") as f:
            slides = json.load(f)
    else:
        slides = ROTEIRO_PADRAO

    pasta_tmp = Path("tmp_short")
    pasta_tmp.mkdir(exist_ok=True)

    clipes = []
    for i, slide in enumerate(slides):
        png = pasta_tmp / f"slide_{i:02d}.png"
        clipe = pasta_tmp / f"clipe_{i:02d}.mp4"
        desenhar_slide(slide, i, len(slides), png)
        duracao = float(slide.get("duracao", 3.5))
        gerar_clipe_animado(png, duracao, clipe)
        clipes.append(clipe)

    lista_concat = pasta_tmp / "clipes.txt"
    lista_concat.write_text(
        "".join(f"file '{c.resolve()}'\n" for c in clipes),
        encoding="utf-8",
    )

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
        "-c:v", "copy",
        "-movflags", "+faststart",
        saida_mp4,
    ]

    subprocess.run(cmd, check=True)
    print(f"Vídeo v2.0 gerado com sucesso: {saida_mp4}")


if __name__ == "__main__":
    audio = "narracao.mp3" if os.path.exists("narracao.mp3") else None
    montar_video(audio_path=audio)
