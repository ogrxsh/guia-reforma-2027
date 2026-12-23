import json
import os
import subprocess
import textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

# Resolução vertical (Shorts / Reels / TikTok)
LARGURA, ALTURA = 1080, 1920

# Paleta Editorial / Jornal Digital
COR_FUNDO = "#F8FAFC"
COR_PAPEL_CARD = "#FFFFFF"
COR_TINTA = "#0F172A"
COR_SUBTEXTO = "#334155"
COR_LINHA = "#CBD5E1"
COR_LINHA_SUAVE = "#E2E8F0"
COR_VERMELHO = "#DC2626"
COR_VERDE = "#16A34A"
COR_AZUL = "#2563EB"

DESTAQUES = {
    "vermelho": COR_VERMELHO,
    "verde": COR_VERDE,
    "azul": COR_AZUL,
}

# Roteiro padrão (pode ser sobrescrito com roteiro.json)
ROTEIRO_PADRAO = [
    {
        "editoria": "PLANTÃO TRIBUTÁRIO",
        "cor": "vermelho",
        "manchete": "Aluga imóvel no CPF? Cuidado com duas datas",
        "linha_fina": "Muita gente ainda acha que o limite é R$ 240 mil e que tudo foi adiado. Não é bem assim.",
        "destaque_label": "STATUS ATUAL",
        "destaque_valor": "2 datas em vigor",
        "rodape": "Atualizado em 22/12/2026",
        "ticker": "REFORMA TRIBUTÁRIA 2027 • DADOS OFICIAIS",
        "duracao": 4.5,
    },
    {
        "editoria": "DATA MANTIDA • URGENTE",
        "cor": "vermelho",
        "manchete": "1º de janeiro de 2027: NFS-e de locação",
        "linha_fina": "Mesmo com o adiamento de outros tributos, a emissão da NFS-e de locação segue prevista para janeiro.",
        "destaque_label": "OBRIGAÇÃO IMEDIATA",
        "destaque_valor": "01/01/2027",
        "rodape": "Organize seu cadastro antes da virada",
        "ticker": "LOCAÇÃO PF • ATENÇÃO AO CALENDÁRIO",
        "duracao": 4.5,
    },
    {
        "editoria": "DECISÃO DO STF",
        "cor": "verde",
        "manchete": "1º de março de 2027: CBS/IBS/IS",
        "linha_fina": "A cobrança foi adiada para março por decisão do STF, ainda pendente de referendo.",
        "destaque_label": "NOVO PRAZO DE COBRANÇA",
        "destaque_valor": "01/03/2027",
        "rodape": "Fonte verificada em 22/12/2026",
        "ticker": "ADIAMENTO PENDENTE DE REFERENDO NO STF",
        "duracao": 4.5,
    },
    {
        "editoria": "MITO VS. FATO",
        "cor": "azul",
        "manchete": "O limite não é mais R$ 240 mil por ano",
        "linha_fina": "A referência atualizada é analisada junto com o critério de 4 ou mais imóveis alugados no CPF.",
        "destaque_label": "REFERÊNCIA ATUALIZADA",
        "destaque_valor": "~R$ 260,5 mil/ano",
        "rodape": "Evite erro de planejamento em 2027",
        "ticker": "CORREÇÃO OFICIAL • LOCAÇÃO PESSOA FÍSICA",
        "duracao": 5.0,
    },
    {
        "editoria": "DIAGNÓSTICO GRATUITO",
        "cor": "azul",
        "manchete": "Descubra sua faixa de risco em 1 minuto",
        "linha_fina": "Quiz rápido para Aluguel PF, Autônomo/MEI e Simples Nacional. Sem cadastro e direto no aparelho.",
        "destaque_label": "ACESSE AGORA",
        "destaque_valor": "Link na bio",
        "rodape": "Guia Reforma 2027 • Sem economês",
        "ticker": "DIAGNÓSTICO 100% GRATUITO E PRIVADO",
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

    margem_x = 76
    largura_util = LARGURA - 2 * margem_x
    cor_destaque = DESTAQUES.get(slide.get("cor", "azul"), COR_AZUL)

    # 1. Barra de progresso editorial no topo
    progresso = (indice + 1) / total
    draw.rectangle([0, 0, LARGURA, 16], fill=COR_LINHA_SUAVE)
    draw.rectangle([0, 0, int(LARGURA * progresso), 16], fill=cor_destaque)

    # 2. Cabeçalho do jornal (Masthead)
    fonte_masthead = carregar_fonte(34, negrito=True)
    fonte_meta = carregar_fonte(24, negrito=False)
    y_topo = 100
    draw.text((margem_x, y_topo), "GUIA REFORMA 2027", font=fonte_masthead, fill=COR_TINTA)

    pagina_txt = f"EDIÇÃO DIGITAL  •  {indice + 1:02d}/{total:02d}"
    bbox_pag = draw.textbbox((0, 0), pagina_txt, font=fonte_meta)
    draw.text(
        (LARGURA - margem_x - (bbox_pag[2] - bbox_pag[0]), y_topo + 6),
        pagina_txt,
        font=fonte_meta,
        fill=COR_SUBTEXTO,
    )

    # Linha dupla de jornal abaixo do cabeçalho
    draw.rectangle([margem_x, y_topo + 58, LARGURA - margem_x, y_topo + 64], fill=COR_TINTA)
    draw.rectangle([margem_x, y_topo + 72, LARGURA - margem_x, y_topo + 74], fill=COR_LINHA)

    # 3. Corpo principal (área limpa de leitura)
    y_atual = 290

    # Tarja de editoria / plantão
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

    # Manchete
    fonte_manchete = carregar_fonte(76, negrito=True)
    for linha in textwrap.wrap(slide["manchete"], width=18):
        draw.text((margem_x, y_atual), linha, font=fonte_manchete, fill=COR_TINTA)
        y_atual += 94

    # Divisória curta editorial
    y_atual += 28
    draw.rectangle([margem_x, y_atual, margem_x + 140, y_atual + 8], fill=cor_destaque)
    y_atual += 52

    # Linha-fina (subtítulo)
    fonte_linha_fina = carregar_fonte(44, negrito=False)
    for linha in textwrap.wrap(slide["linha_fina"], width=30):
        draw.text((margem_x, y_atual), linha, font=fonte_linha_fina, fill=COR_SUBTEXTO)
        y_atual += 66

    # 4. Caixa de dado em destaque (estilo infográfico de jornal)
    if slide.get("destaque_valor"):
        box_y = max(y_atual + 80, 1140)
        box_h = 210
        draw.rectangle(
            [margem_x, box_y, LARGURA - margem_x, box_y + box_h],
            fill=COR_PAPEL_CARD,
            outline=COR_LINHA,
            width=3,
        )
        # Filete lateral esquerdo na cor de destaque
        draw.rectangle([margem_x, box_y, margem_x + 16, box_y + box_h], fill=cor_destaque)

        fonte_lbl = carregar_fonte(26, negrito=True)
        fonte_val = carregar_fonte(64, negrito=True)
        draw.text(
            (margem_x + 50, box_y + 42),
            slide.get("destaque_label", "DESTAQUE").upper(),
            font=fonte_lbl,
            fill=COR_SUBTEXTO,
        )
        draw.text(
            (margem_x + 50, box_y + 94),
            slide["destaque_valor"],
            font=fonte_val,
            fill=COR_TINTA,
        )

    # 5. Rodapé editorial + Ticker inferior
    fonte_rodape = carregar_fonte(26, negrito=True)
    y_rodape = 1520
    draw.line([margem_x, y_rodape, LARGURA - margem_x, y_rodape], fill=COR_LINHA, width=2)
    draw.text(
        (margem_x, y_rodape + 26),
        slide.get("rodape", "Guia Reforma 2027"),
        font=fonte_rodape,
        fill=cor_destaque,
    )

    # Faixa escura tipo ticker de telejornal (na margem segura antes da UI do app)
    ticker_y = 1620
    ticker_h = 74
    draw.rectangle([0, ticker_y, LARGURA, ticker_y + ticker_h], fill=COR_TINTA)
    fonte_ticker = carregar_fonte(24, negrito=True)
    ticker_txt = slide.get("ticker", "GUIA REFORMA 2027 • INFORMAÇÃO VERIFICADA").upper()
    draw.text((margem_x, ticker_y + 23), ticker_txt, font=fonte_ticker, fill="#FFFFFF")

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
