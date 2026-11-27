#!/usr/bin/env python3
"""Gera o DOCX do relatório final de MVP do 3E Operações.

Fonte: docs/relatorio-mvp/relatorio.md
Saída: docs/relatorio-mvp-3e-operacoes-2026-11-25.docx

Uso: python scripts/gerar-relatorio-mvp.py
"""
from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Emu, Pt, RGBColor
from PIL import Image

RAIZ = Path(__file__).resolve().parents[1]
DOCS = RAIZ / "docs"
REL = DOCS / "relatorio-mvp"
FONTE = REL / "relatorio.md"
SAIDA = DOCS / "relatorio-mvp-3e-operacoes-2026-11-25.docx"
LOGOS = DOCS / "apresentacao" / "logos.png"

NAVY = RGBColor(0x0F, 0x1B, 0x33)
AZUL = RGBColor(0x2F, 0x5F, 0xD0)
TEAL = RGBColor(0x0E, 0x74, 0x90)
CINZA = RGBColor(0x4A, 0x55, 0x68)
CINZA_CLARO = RGBColor(0x7A, 0x86, 0x99)
PRETO = RGBColor(0x1A, 0x22, 0x33)
BRANCO = RGBColor(0xFF, 0xFF, 0xFF)
AZUL_CLARO = RGBColor(0xEE, 0xF2, 0xFB)
CINZA_FUNDO = RGBColor(0xF7, 0xF8, 0xFB)

LARGURA_TEXTO = Cm(16.6)


# --------------------------------------------------------------------------- #
# Helpers gerais
# --------------------------------------------------------------------------- #
def definir_fonte(run, nome="Calibri", tamanho=10.5, cor=PRETO, negrito=False, italico=False):
    run.font.name = nome
    run.font.size = Pt(tamanho)
    run.font.color.rgb = cor
    run.bold = negrito
    run.italic = italico
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.append(rFonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rFonts.set(qn(attr), nome)


def sombrear(celula, cor: str | RGBColor):
    if isinstance(cor, RGBColor):
        cor = str(cor)
    tcPr = celula._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), cor.replace("#", ""))
    tcPr.append(shd)


def borda_celula(celula, lados=("top", "left", "bottom", "right"), cor="D7DCE5", sz=6):
    tcPr = celula._tc.get_or_add_tcPr()
    tcBorders = tcPr.find(qn("w:tcBorders"))
    if tcBorders is None:
        tcBorders = OxmlElement("w:tcBorders")
        tcPr.append(tcBorders)
    for lado in lados:
        el = OxmlElement(f"w:{lado}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), str(sz))
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), cor)
        tcBorders.append(el)


def borda_paragrafo_inferior(paragrafo, cor="2F5FD0", sz=12):
    pPr = paragrafo._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), str(sz))
    bottom.set(qn("w:space"), "6")
    bottom.set(qn("w:color"), cor)
    pBdr.append(bottom)
    pPr.append(pBdr)


def adicionar_campo(paragrafo, instrucao: str):
    run = paragrafo.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = instrucao
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    texto = OxmlElement("w:t")
    texto.text = "1"
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    for el in (fld_begin, instr, fld_sep, texto, fld_end):
        run._r.append(el)


def definir_margens_celula(celula, top=0.16, bottom=0.16, left=0.2, right=0.2):
    tcPr = celula._tc.get_or_add_tcPr()
    mar = OxmlElement("w:tcMar")
    for lado, valor in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        el = OxmlElement(f"w:{lado}")
        el.set(qn("w:w"), str(int(Cm(valor).twips)))
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    tcPr.append(mar)


def impedir_quebra_linha(linha):
    trPr = linha._tr.get_or_add_trPr()
    el = OxmlElement("w:cantSplit")
    trPr.append(el)


def repetir_cabecalho(linha):
    trPr = linha._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader")
    el.set(qn("w:val"), "true")
    trPr.append(el)


def fixar_layout_tabela(tabela):
    tblPr = tabela._tbl.tblPr
    largura = OxmlElement("w:tblW")
    largura.set(qn("w:w"), str(int(LARGURA_TEXTO.twips)))
    largura.set(qn("w:type"), "dxa")
    tblPr.append(largura)

    # A ordem dos filhos de tblPr é validada pelo Word; reordena conforme o schema.
    ordem = {
        "tblStyle": 1, "tblpPr": 2, "tblOverlap": 3, "bidiVisual": 4,
        "tblStyleRowBandSize": 5, "tblStyleColBandSize": 6, "tblW": 7,
        "jc": 8, "tblCellSpacing": 9, "tblInd": 10, "tblBorders": 11,
        "shd": 12, "tblLayout": 13, "tblCellMar": 14, "tblLook": 15,
        "tblCaption": 16, "tblDescription": 17,
    }
    filhos = list(tblPr)
    filhos.sort(key=lambda el: ordem.get(el.tag.split("}")[-1], 99))
    for el in filhos:
        tblPr.remove(el)
    for el in filhos:
        tblPr.append(el)


def definir_grid(tabela, larguras):
    grid = tabela._tbl.tblGrid
    for coluna, largura in zip(grid.gridCol_lst, larguras):
        coluna.set(qn("w:w"), str(int(largura.twips)))


def configurar_pagina(section):
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.left_margin = Cm(2.2)
    section.right_margin = Cm(2.2)
    section.top_margin = Cm(1.9)
    section.bottom_margin = Cm(1.7)
    section.header_distance = Cm(0.9)
    section.footer_distance = Cm(0.8)


def configurar_cabecalho_rodape(section):
    section.different_first_page_header_footer = True

    header = section.header
    p = header.paragraphs[0]
    p.text = ""
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = p.add_run("3E OPERAÇÕES  ·  RELATÓRIO FINAL DE MVP")
    definir_fonte(run, "Calibri", 7.5, CINZA_CLARO)
    borda_paragrafo_inferior(p, "D7DCE5", 4)

    footer = section.footer
    p = footer.paragraphs[0]
    p.text = ""
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("Página ")
    definir_fonte(run, "Calibri", 8, CINZA_CLARO)
    adicionar_campo(p, "PAGE")
    run = p.add_run(" de ")
    definir_fonte(run, "Calibri", 8, CINZA_CLARO)
    adicionar_campo(p, "NUMPAGES")
    run = p.add_run("   ·   3E Operações · 2026")
    definir_fonte(run, "Calibri", 8, CINZA_CLARO)


# --------------------------------------------------------------------------- #
# Inline e blocos
# --------------------------------------------------------------------------- #
def add_inline(paragrafo, texto: str, tamanho: float = 10.5, cor=PRETO, negrito=False):
    tokens = re.split(r"(\*\*.+?\*\*|`[^`]+`)", texto)
    for token in tokens:
        if not token:
            continue
        if token.startswith("**") and token.endswith("**"):
            add_inline(paragrafo, token[2:-2], tamanho, cor, True)
        elif token.startswith("`") and token.endswith("`"):
            run = paragrafo.add_run(token[1:-1])
            definir_fonte(run, "Consolas", max(7.6, tamanho - 1.2), RGBColor(0x33, 0x41, 0x55), negrito)
        else:
            run = paragrafo.add_run(token)
            definir_fonte(run, "Calibri", tamanho, cor, negrito)


def add_paragrafo(doc, texto: str, tamanho=10.5, espaco_depois=7, italico=False,
                  alinhamento=None, cor=PRETO, entrelinha=1.18):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(espaco_depois)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.line_spacing = entrelinha
    if alinhamento is not None:
        p.alignment = alinhamento
    add_inline(p, texto, tamanho, cor)
    if italico:
        for run in p.runs:
            run.italic = True
    return p


def add_bullet(doc, texto: str, nivel: int = 0):
    p = doc.add_paragraph(style="List Bullet" if nivel == 0 else "List Bullet 2")
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.14
    add_inline(p, texto, 10.3)
    return p


def add_numerado(doc, texto: str):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.9)
    p.paragraph_format.first_line_indent = Cm(-0.55)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.14
    add_inline(p, texto, 10.3)
    return p


def add_citacao(doc, texto: str):
    tabela = doc.add_table(rows=1, cols=1)
    tabela.alignment = WD_TABLE_ALIGNMENT.CENTER
    tabela.autofit = False
    celula = tabela.rows[0].cells[0]
    celula.width = LARGURA_TEXTO
    sombrear(celula, "EEF2FB")
    borda_celula(celula, ("left",), "2F5FD0", 18)
    borda_celula(celula, ("top", "bottom", "right"), "EEF2FB", 6)
    definir_margens_celula(celula, 0.22, 0.22, 0.3, 0.3)
    p = celula.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.16
    add_inline(p, texto, 9.8, NAVY)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def add_tabela(doc, cabecalhos, linhas, tamanho=8.6):
    tabela = doc.add_table(rows=1, cols=len(cabecalhos))
    tabela.style = "Table Grid"
    tabela.alignment = WD_TABLE_ALIGNMENT.CENTER
    tabela.autofit = False
    fixar_layout_tabela(tabela)

    larguras = calcular_larguras(cabecalhos, linhas)
    definir_grid(tabela, larguras)

    header = tabela.rows[0]
    repetir_cabecalho(header)
    for i, cabecalho in enumerate(cabecalhos):
        celula = header.cells[i]
        celula.width = larguras[i]
        celula.text = ""
        sombrear(celula, "1F3864")
        definir_margens_celula(celula)
        celula.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p = celula.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.keep_with_next = True
        run = p.add_run(cabecalho.replace("`", "").replace("**", ""))
        definir_fonte(run, "Calibri", tamanho, BRANCO, True)

    for r_idx, linha in enumerate(linhas):
        cells = tabela.add_row().cells
        for i, valor in enumerate(linha):
            celula = cells[i]
            celula.width = larguras[i]
            celula.text = ""
            definir_margens_celula(celula)
            celula.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            if r_idx % 2 == 1:
                sombrear(celula, "F7F8FB")
            p = celula.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.05
            add_inline(p, valor, tamanho, PRETO)

    doc.add_paragraph().paragraph_format.space_after = Pt(4)
    return tabela


def calcular_larguras(cabecalhos, linhas):
    total = 16.6
    n = len(cabecalhos)
    pesos = []
    minimos = []
    for i in range(n):
        textos = [cabecalhos[i]] + [linha[i] for linha in linhas[:20]]
        amostras = sorted(textos, key=len)
        p75 = len(amostras[int(0.75 * (len(amostras) - 1))])
        # Palavras longas (ex.: nome de view) não podem quebrar no meio.
        maior_palavra = max((len(t) for texto in textos for t in texto.replace("`", "").split()), default=0)
        pesos.append(max(11, min(p75 * 0.85, 38)))
        minimos.append(min(5.6, max(2.4, maior_palavra * 0.155 + 0.5)))

    livre = list(range(n))
    larguras = [0.0] * n
    sobra = total
    while livre:
        soma = sum(pesos[i] for i in livre)
        for i in livre:
            larguras[i] = sobra * pesos[i] / soma
        apertados = [i for i in livre if larguras[i] < minimos[i]]
        if not apertados:
            break
        for i in apertados:
            larguras[i] = minimos[i]
            sobra -= minimos[i]
            livre.remove(i)

    larguras = [max(2.4, min(w, 8.0)) for w in larguras]
    fator = total / sum(larguras)
    larguras = [Cm(w * fator) for w in larguras]
    return larguras


def add_codigo(doc, linhas):
    tabela = doc.add_table(rows=1, cols=1)
    tabela.alignment = WD_TABLE_ALIGNMENT.CENTER
    tabela.autofit = False
    celula = tabela.rows[0].cells[0]
    celula.width = LARGURA_TEXTO
    sombrear(celula, "F4F6FA")
    borda_celula(celula, cor="D7DCE5", sz=6)
    definir_margens_celula(celula, 0.22, 0.22, 0.3, 0.3)
    p = celula.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.0
    for i, linha in enumerate(linhas):
        run = p.add_run(linha)
        definir_fonte(run, "Consolas", 8.2, RGBColor(0x33, 0x41, 0x55))
        if i < len(linhas) - 1:
            run.add_break()
    doc.add_paragraph().paragraph_format.space_after = Pt(4)


def sem_bordas(tabela):
    tblPr = tabela._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for lado in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{lado}")
        el.set(qn("w:val"), "none")
        el.set(qn("w:sz"), "0")
        borders.append(el)
    tblPr.append(borders)


def add_figura(doc, caminhos, legenda=None):
    largura_max = 16.4
    if len(caminhos) > 1:
        largura = 4.9
    else:
        with Image.open(caminhos[0]) as im:
            razao = im.size[0] / im.size[1]
        largura = 6.8 if razao < 0.8 else largura_max

    tabela = doc.add_table(rows=1, cols=1)
    tabela.alignment = WD_TABLE_ALIGNMENT.CENTER
    tabela.autofit = False
    fixar_layout_tabela(tabela)
    sem_bordas(tabela)
    tabela.rows[0].height = Cm(0.2)

    celula = tabela.rows[0].cells[0]
    celula.width = Cm(16.6)
    definir_margens_celula(celula, 0.0, 0.0, 0.0, 0.0)
    impedir_quebra_linha(tabela.rows[0])

    p = celula.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(10)
    p.paragraph_format.keep_together = True

    for i, caminho in enumerate(caminhos):
        run = p.add_run()
        run.add_picture(str(caminho), width=Cm(largura))
        if i < len(caminhos) - 1:
            run.add_text("  ")

    if legenda:
        p.add_run().add_break(WD_BREAK.LINE)
        inicio = len(p.runs)
        add_inline(p, legenda, 8.4, CINZA_CLARO)
        for run in p.runs[inicio:]:
            run.italic = True


def h1(doc, texto, quebra=True):
    p = doc.add_heading(texto, level=1)
    if quebra:
        p.paragraph_format.page_break_before = True
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(10)
    p.paragraph_format.keep_with_next = True
    for run in p.runs:
        definir_fonte(run, "Calibri", 19, NAVY, True)
    borda_paragrafo_inferior(p, "2F5FD0", 12)
    return p


def h2(doc, texto):
    p = doc.add_heading(texto, level=2)
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_with_next = True
    for run in p.runs:
        definir_fonte(run, "Calibri", 13.2, AZUL, True)
    return p


def h3(doc, texto):
    p = doc.add_heading(texto, level=3)
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    for run in p.runs:
        definir_fonte(run, "Calibri", 11.2, TEAL, True)
    return p


# --------------------------------------------------------------------------- #
# Capa e sumário
# --------------------------------------------------------------------------- #
def capa(doc):
    tabela = doc.add_table(rows=1, cols=1)
    tabela.alignment = WD_TABLE_ALIGNMENT.CENTER
    tabela.autofit = False
    celula = tabela.rows[0].cells[0]
    celula.width = LARGURA_TEXTO
    sombrear(celula, "0F1B33")
    borda_celula(celula, cor="0F1B33", sz=4)
    definir_margens_celula(celula, 0.9, 0.9, 1.1, 1.1)

    p = celula.paragraphs[0]
    p.paragraph_format.space_after = Pt(2)
    run = p.add_run("3E FERRO E A\u00c7O")
    definir_fonte(run, "Calibri", 9, RGBColor(0x9D, 0xB4, 0xE8), True)

    p = celula.add_paragraph()
    p.paragraph_format.space_before = Pt(46)
    p.paragraph_format.space_after = Pt(4)
    run = p.add_run("Relatório Final de MVP")
    definir_fonte(run, "Calibri", 33, BRANCO, True)

    p = celula.add_paragraph()
    p.paragraph_format.space_after = Pt(6)
    run = p.add_run("3E Operações")
    definir_fonte(run, "Calibri", 20, RGBColor(0xC9, 0xD6, 0xF2), False)

    p = celula.add_paragraph()
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(0)
    run = p.add_run("Da operação em papel à visão confiável do pedido")
    definir_fonte(run, "Calibri", 12, RGBColor(0x9D, 0xB4, 0xE8), False)

    esp = doc.add_paragraph()
    esp.paragraph_format.space_after = Pt(26)

    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(4)
    run = p.add_run("Documento de produto, validação e modelo de negócio")
    definir_fonte(run, "Calibri", 12.5, NAVY, True)

    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(18)
    run = p.add_run(
        "Síntese do problema, da solução, das telas, dos requisitos, da arquitetura, "
        "do banco de dados e das evidências de validação do MVP."
    )
    definir_fonte(run, "Calibri", 10, CINZA)

    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(12)
    borda_paragrafo_inferior(p, "D7DCE5", 6)

    dados = [
        ("Versão", "1.0 — entrega final"),
        ("Data", "25 de novembro de 2026"),
        ("Projeto", "3E Operações · camada operacional sobre o Top Gerente"),
        ("Escopo", "Pedido, produção, ocorrências, saldo, expedição e administração"),
        ("Base", "Código, banco, testes e capturas reais do ambiente de demonstração"),
        ("Status", "MVP funcional · piloto ainda não iniciado"),
    ]
    tabela = doc.add_table(rows=0, cols=2)
    tabela.autofit = False
    for rotulo, valor in dados:
        cells = tabela.add_row().cells
        cells[0].width = Cm(3.4)
        cells[1].width = Cm(13.0)
        for i, txt in enumerate((rotulo, valor)):
            cells[i].text = ""
            definir_margens_celula(cells[i], 0.08, 0.08, 0.0, 0.2)
            p = cells[i].paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            run = p.add_run(txt)
            if i == 0:
                definir_fonte(run, "Calibri", 8.5, CINZA_CLARO, True)
            else:
                definir_fonte(run, "Calibri", 9.2, NAVY)

    esp = doc.add_paragraph()
    esp.paragraph_format.space_after = Pt(10)

    if LOGOS.exists():
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run()
        run.add_picture(str(LOGOS), width=Cm(12.2))

    doc.add_page_break()


def sumario(doc):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(4)
    run = p.add_run("Sumário")
    definir_fonte(run, "Calibri", 22, NAVY, True)
    borda_paragrafo_inferior(p, "2F5FD0", 12)

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(14)
    run = p.add_run(
        "Os títulos abaixo são gerados automaticamente. No Word, atualize com Ctrl+A e F9 "
        "ou clique com o botão direito no sumário e escolha “Atualizar campo”."
    )
    definir_fonte(run, "Calibri", 8.6, CINZA_CLARO, italico=True)

    p = doc.add_paragraph()
    adicionar_campo(p, 'TOC \\o "1-2" \\h \\z \\u')

    esp = doc.add_paragraph()
    esp.paragraph_format.space_before = Pt(18)

    add_citacao(
        doc,
        "**Como ler este relatório.** O capítulo 1 descreve o problema; os capítulos 2 e 3 "
        "cobrem pessoas e requisitos; os capítulos 4 a 6 apresentam a solução, as telas e o valor; "
        "os capítulos 7 a 10 tratam de negócio, tecnologia, método e banco; os capítulos 11 e 12 "
        "trazem evidências e roadmap. As lacunas estão declaradas, não escondidas.",
    )
    doc.add_page_break()


# --------------------------------------------------------------------------- #
# Parser do Markdown
# --------------------------------------------------------------------------- #
def parsear(md: str):
    linhas = md.splitlines()
    blocos = []
    i = 0
    while i < len(linhas):
        linha = linhas[i]
        s = linha.strip()

        if not s:
            i += 1
            continue

        if s == "<!-- pagebreak -->":
            blocos.append(("pagebreak", None))
            i += 1
            continue

        if s.startswith("```"):
            i += 1
            codigo = []
            while i < len(linhas) and not linhas[i].strip().startswith("```"):
                codigo.append(linhas[i].rstrip())
                i += 1
            i += 1
            blocos.append(("codigo", codigo))
            continue

        if s.startswith("### "):
            blocos.append(("h3", s[4:].strip()))
            i += 1
            continue

        if s.startswith("## "):
            blocos.append(("h1", s[3:].strip()))
            i += 1
            continue

        if s.startswith("> "):
            citacao = []
            while i < len(linhas) and linhas[i].strip().startswith(">"):
                citacao.append(linhas[i].strip()[1:].strip())
                i += 1
            blocos.append(("citacao", " ".join(citacao)))
            continue

        if s.startswith("![") and "](" in s:
            m = re.match(r"!\[(.*?)\]\(([^)]+)\)", s)
            if m:
                caminhos = [REL / p.strip() for p in m.group(2).split("|")]
                legenda = None
                if i + 1 < len(linhas):
                    prox = linhas[i + 1].strip()
                    if prox.startswith("*") and prox.endswith("*") and not prox.startswith("**"):
                        legenda = prox.strip("*").strip()
                        i += 1
                blocos.append(("figura", (caminhos, legenda)))
                i += 1
                continue

        if s.startswith("|"):
            cabecalho = [c.strip() for c in s.strip("|").split("|")]
            i += 1
            if i < len(linhas) and set(linhas[i].strip().replace("|", "").replace("-", "").replace(":", "").replace(" ", "")) == set():
                i += 1
            linhas_tabela = []
            while i < len(linhas) and linhas[i].strip().startswith("|"):
                celulas = [c.strip() for c in linhas[i].strip().strip("|").split("|")]
                linhas_tabela.append(celulas)
                i += 1
            blocos.append(("tabela", (cabecalho, linhas_tabela)))
            continue

        if s.startswith("- "):
            itens = []
            while i < len(linhas) and linhas[i].strip().startswith("- "):
                itens.append(linhas[i].strip()[2:].strip())
                i += 1
            blocos.append(("bullets", itens))
            continue

        if re.match(r"^\d+\.\s", s):
            itens = []
            while i < len(linhas) and re.match(r"^\d+\.\s", linhas[i].strip()):
                itens.append(linhas[i].strip())
                i += 1
            blocos.append(("numeros", itens))
            continue

        if s.startswith("*") and s.endswith("*") and not s.startswith("**"):
            blocos.append(("legenda", s.strip("*").strip()))
            i += 1
            continue

        paragrafo = [s]
        i += 1
        while i < len(linhas):
            prox = linhas[i].strip()
            if (
                not prox
                or prox.startswith(("#", "- ", "> ", "|", "![", "```", "*"))
                or re.match(r"^\d+\.\s", prox)
            ):
                break
            paragrafo.append(prox)
            i += 1
        blocos.append(("paragrafo", " ".join(paragrafo)))

    return blocos


def main():
    md = FONTE.read_text(encoding="utf-8")
    blocos = parsear(md)

    doc = Document()
    section = doc.sections[0]
    configurar_pagina(section)
    configurar_cabecalho_rodape(section)

    estilo = doc.styles["Normal"]
    estilo.font.name = "Calibri"
    estilo.font.size = Pt(10.5)
    estilo.font.color.rgb = PRETO
    estilo.paragraph_format.space_after = Pt(6)

    capa(doc)
    sumario(doc)

    primeira_h1 = True
    for tipo, valor in blocos:
        if tipo == "h1":
            h1(doc, valor, quebra=not primeira_h1)
            primeira_h1 = False
        elif tipo == "h3":
            h3(doc, valor)
        elif tipo == "paragrafo":
            add_paragrafo(doc, valor)
        elif tipo == "bullets":
            for item in valor:
                add_bullet(doc, item)
            doc.add_paragraph().paragraph_format.space_after = Pt(2)
        elif tipo == "numeros":
            for item in valor:
                add_numerado(doc, item)
            doc.add_paragraph().paragraph_format.space_after = Pt(2)
        elif tipo == "citacao":
            add_citacao(doc, valor)
        elif tipo == "tabela":
            cabecalho, linhas = valor
            n_col = len(cabecalho)
            linhas = [l for l in linhas if len(l) == n_col]
            add_tabela(doc, cabecalho, linhas)
        elif tipo == "codigo":
            add_codigo(doc, valor)
        elif tipo == "figura":
            caminhos, legenda = valor
            add_figura(doc, caminhos, legenda)
        elif tipo == "legenda":
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(8)
            add_inline(p, valor, 8.6, CINZA_CLARO)
            for run in p.runs:
                run.italic = True
        elif tipo == "pagebreak":
            doc.add_page_break()

    doc.core_properties.title = "Relatório Final de MVP — 3E Operações"
    doc.core_properties.author = "3E Operações"
    doc.core_properties.subject = "MVP, produto, validação e modelo de negócio"
    doc.core_properties.keywords = "3E, operações, MVP, spec-driven, Top Gerente"

    doc.save(SAIDA)
    print(f"DOCX gerado: {SAIDA}")
    print(f"Blocos: {len(blocos)}")


if __name__ == "__main__":
    main()
