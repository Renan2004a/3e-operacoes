#!/usr/bin/env python3
"""Gera os diagramas do relatório final de MVP do 3E Operações.

Uso: python scripts/gerar-diagramas-relatorio.py
Saída: docs/relatorio-mvp/img/*.png
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

RAIZ = Path(__file__).resolve().parents[1]
SAIDA = RAIZ / "docs" / "relatorio-mvp" / "img"
SAIDA.mkdir(parents=True, exist_ok=True)

NAVY = "#0F1B33"
AZUL = "#2F5FD0"
TEAL = "#0E7490"
CINZA = "#4A5568"
LINHA = "#D7DCE5"
CLARO = "#EEF2FB"
AREIA = "#F7F8FB"
VERDE = "#166534"
AMBAR = "#B45309"
VERMELHO = "#B91C1C"
BRANCO = "#FFFFFF"

plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["axes.unicode_minus"] = False


def caixa(ax, x, y, w, h, face=BRANCO, edge=LINHA, lw=1.1, raio=0.9, z=2):
    p = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle=f"round,pad=0,rounding_size={raio}",
        linewidth=lw,
        edgecolor=edge,
        facecolor=face,
        zorder=z,
    )
    ax.add_patch(p)
    return p


def seta(ax, x1, y1, x2, y2, cor=AZUL, lw=1.5, estilo="-|>", rad=0.0, z=3):
    p = FancyArrowPatch(
        (x1, y1),
        (x2, y2),
        arrowstyle=estilo,
        mutation_scale=13,
        linewidth=lw,
        color=cor,
        connectionstyle=f"arc3,rad={rad}",
        zorder=z,
        shrinkA=0,
        shrinkB=0,
    )
    ax.add_patch(p)


def texto(ax, x, y, s, size=9, cor=NAVY, peso="normal", ha="left", va="center", z=5, **kw):
    ax.text(x, y, s, fontsize=size, color=cor, fontweight=peso, ha=ha, va=va, zorder=z, **kw)


def etiqueta(ax, x, y, s, cor=AZUL, face=CLARO, size=7.5):
    ax.text(
        x,
        y,
        s,
        fontsize=size,
        color=cor,
        fontweight="bold",
        ha="left",
        va="center",
        zorder=6,
        bbox=dict(boxstyle="round,pad=0.32,rounding_size=0.3", facecolor=face, edgecolor="none"),
    )


# --------------------------------------------------------------------------- #
# 1. Fluxo ponta a ponta
# --------------------------------------------------------------------------- #
def fluxo():
    fig, ax = plt.subplots(figsize=(13, 7.6), dpi=200)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")
    fig.patch.set_facecolor(BRANCO)

    texto(ax, 4, 95, "Fluxo ponta a ponta do pedido", 19, NAVY, "bold")
    texto(
        ax,
        4,
        90.2,
        "O pedido nasce no Top Gerente e passa a ser acompanhado pelo 3E Operações, setor por setor, até a entrega.",
        9.2,
        CINZA,
    )

    etapas = [
        ("1", "VENDEDOR", "Pedido no Top Gerente", "Cliente, itens, quantidades\ne condições comerciais", AZUL),
        ("2", "INTEGRAÇÃO", "Importação sob demanda", "Conector local lê o legado\n(somente SELECT) e devolve", TEAL),
        ("3", "SISTEMA", "Itens por setor", "Desmembramento, regras de\nclassificação e prioridade", AZUL),
        ("4", "OPERADOR", "Fila e execução", "Aponta produzido/separado,\nperdas, pausas e ocorrências", TEAL),
        ("5", "EXPEDIÇÃO", "Disponível e entrega", "Entrega total ou parcial;\nexceção só com gerente", AZUL),
        ("6", "GESTÃO", "Saldo, prazo e alertas", "Painel, ocorrências, remessas\ne histórico auditável", TEAL),
    ]

    pos = [(4, 60), (36, 60), (68, 60), (68, 24), (36, 24), (4, 24)]
    w, h = 28, 25

    for i, ((num, ator, titulo, desc, cor), (x, y)) in enumerate(zip(etapas, pos)):
        caixa(ax, x, y, w, h, face=BRANCO, edge=LINHA, lw=1.2)
        caixa(ax, x, y + h - 1.1, w, 1.1, face=cor, edge=cor, lw=1.2, raio=0.0, z=3)
        # número
        ax.add_patch(
            plt.Circle((x + 4.2, y + h - 4.6), 2.5, facecolor=cor, edgecolor="none", zorder=5)
        )
        texto(ax, x + 4.2, y + h - 4.6, num, 11, BRANCO, "bold", ha="center")
        texto(ax, x + 8.2, y + h - 4.6, ator, 8.2, cor, "bold")
        texto(ax, x + 2.6, y + h - 9.6, titulo, 11, NAVY, "bold")
        texto(ax, x + 2.6, y + h - 15.2, desc, 8.2, CINZA, va="top", linespacing=1.5)

    # setas horizontais e verticais (snake)
    seta(ax, 32.4, 72.5, 35.6, 72.5)
    seta(ax, 64.4, 72.5, 67.6, 72.5)
    seta(ax, 82, 59.6, 82, 49.4)
    seta(ax, 67.6, 36.5, 64.4, 36.5)
    seta(ax, 35.6, 36.5, 32.4, 36.5)

    # faixa de estados
    caixa(ax, 4, 8, 92, 10.5, face=AREIA, edge=LINHA, lw=1)
    texto(ax, 6, 15.2, "CONCEITO CENTRAL", 7.6, CINZA, "bold")
    texto(ax, 6, 11.3, "PEDIDO  ≠  PRODUÇÃO  ≠  ENTREGA", 12.5, NAVY, "bold")

    estados = [("SOLICITADO", AZUL), ("EXECUTADO", TEAL), ("ENTREGUE", VERDE)]
    x0 = 49
    for i, (nome, cor) in enumerate(estados):
        cx = x0 + i * 15
        ax.add_patch(plt.Circle((cx, 12.8), 0.9, facecolor=cor, edgecolor="none", zorder=6))
        texto(ax, cx + 2.0, 12.8, nome, 8.2, cor, "bold")
        if i < 2:
            seta(ax, cx + 10.4, 12.8, cx + 13.2, 12.8, cor=CINZA, lw=1.1)

    fig.savefig(SAIDA / "fluxo-ponta-a-ponta.png", bbox_inches="tight", facecolor=BRANCO)
    plt.close(fig)


# --------------------------------------------------------------------------- #
# 2. Arquitetura
# --------------------------------------------------------------------------- #
def arquitetura():
    fig, ax = plt.subplots(figsize=(12.6, 8.2), dpi=200)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")
    fig.patch.set_facecolor(BRANCO)

    texto(ax, 4, 95, "Arquitetura em execução", 19, NAVY, "bold")
    texto(
        ax,
        4,
        90.4,
        "Monólito modular em Next.js, banco próprio e integração somente leitura com o legado.",
        9.2,
        CINZA,
    )

    # usuários
    caixa(ax, 4, 78, 58, 8, face=CLARO, edge="#C7D3EE")
    texto(ax, 6, 82, "NAVEGADOR", 7.5, AZUL, "bold")
    texto(ax, 18, 82, "Operador · Gerente · Vendedor · Expedição · Administração", 8.4, NAVY)

    # app
    caixa(ax, 4, 46, 58, 28, face=BRANCO, edge="#B9C6E4", lw=1.4)
    texto(ax, 6, 71, "NEXT.JS 16 NO RAILWAY", 8, AZUL, "bold")
    texto(ax, 6, 67.2, "Uma aplicação implantável, organizada em módulos", 7.8, CINZA)

    mods = [
        ("UI e Route Handlers", "18 páginas · 35 rotas de API"),
        ("Módulos de domínio", "10 módulos · regras isoladas"),
        ("Prisma 7 + sessão", "MySQL, scrypt, cookie httpOnly"),
    ]
    for i, (titulo, desc) in enumerate(mods):
        y = 58.5 - i * 6.6
        caixa(ax, 6.5, y, 53, 5.6, face=AREIA, edge=LINHA)
        texto(ax, 8.2, y + 3.6, titulo, 8.6, NAVY, "bold")
        texto(ax, 8.2, y + 1.5, desc, 7.8, CINZA)

    # banco app
    caixa(ax, 4, 30, 58, 8, face="#F0FDF4", edge="#BBE5C8")
    texto(ax, 6, 34.6, "MYSQL PRÓPRIO · 3e_operacoes_v2", 8, VERDE, "bold")
    texto(ax, 6, 32.2, "14 tabelas + 5 views · auditoria · jobs de integração", 7.9, CINZA)

    # integração
    caixa(ax, 68, 32, 28, 54, face=AREIA, edge=LINHA)
    texto(ax, 70, 83, "INTEGRAÇÃO", 8, TEAL, "bold")
    texto(ax, 70, 79.8, "Somente leitura, idempotente", 7.6, CINZA)

    blocos = [
        ("Cloudflare Access\n+ Tunnel", "Publica o conector sem\nexpor o banco legado", 66.5),
        ("Conector local (Node 22)", "Rede da 3E · usuário\nMySQL com SELECT", 53),
        ("Top Gerente (MySQL)", "Fonte oficial dos dados\ncomerciais", 39.5),
    ]
    for titulo, desc, y in blocos:
        caixa(ax, 70, y, 24, 10.5, face=BRANCO, edge=LINHA)
        texto(ax, 71.6, y + 7.6, titulo, 8.2, NAVY, "bold", linespacing=1.3)
        texto(ax, 71.6, y + 3.4, desc, 7.4, CINZA, linespacing=1.35)

    seta(ax, 69.6, 66.2, 69.6, 64.0, cor=TEAL)
    seta(ax, 69.6, 52.7, 69.6, 50.5, cor=TEAL)

    # callback do conector para a API (retorno)
    ax.plot([70.2, 68.6], [55.0, 55.0], color=AZUL, lw=1.5, zorder=3)
    ax.plot([68.6, 68.6], [55.0, 34.0], color=AZUL, lw=1.5, zorder=3)
    seta(ax, 68.6, 34.0, 62.4, 34.0, cor=AZUL)
    texto(ax, 69.2, 40.8, "callback + gravação no banco", 7.2, AZUL, "bold", ha="right")

    # limites
    caixa(ax, 4, 12, 92, 14, face=BRANCO, edge=LINHA)
    texto(ax, 6, 23.2, "LIMITES DE PROJETO", 7.6, CINZA, "bold")
    limites = [
        ("Tempo real", "não é websocket: painel\nconsulta e atualiza"),
        ("Offline", "RFN008 adiado;\noperação exige rede"),
        ("Legado", "nunca recebe escrita\ndo novo sistema"),
        ("Deploy", "manual por CLI;\nsem auto-deploy"),
    ]
    for i, (titulo, desc) in enumerate(limites):
        x = 6.5 + i * 22.3
        texto(ax, x, 19.6, titulo, 8, NAVY, "bold")
        texto(ax, x, 15.4, desc, 7.2, CINZA, linespacing=1.35)

    fig.savefig(SAIDA / "arquitetura.png", bbox_inches="tight", facecolor=BRANCO)
    plt.close(fig)


# --------------------------------------------------------------------------- #
# 3. Business Model Canvas
# --------------------------------------------------------------------------- #
def bmc():
    fig, ax = plt.subplots(figsize=(14.2, 8.8), dpi=200)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")
    fig.patch.set_facecolor(BRANCO)

    texto(ax, 3, 96, "Business Model Canvas — hipótese de negócio", 18, NAVY, "bold")
    texto(
        ax,
        3,
        92,
        "Proposta acadêmica para discussão com a 3E; não é contrato nem projeção financeira fechada.",
        8.4,
        CINZA,
    )

    blocos = [
        (3, 44, 17, 44, "PARCEIROS-CHAVE", [
            "3E Ferro e Aço (validação\ne acesso ao legado)",
            "Provedores de nuvem,\nbanco e conectividade",
            "Suporte técnico e\nevolução do produto",
        ], False),
        (20, 66, 14, 22, "ATIVIDADES-CHAVE", [
            "Importar e conferir\npedidos do legado",
            "Evoluir regras e\nespecificações",
            "Treinar e dar suporte",
        ], False),
        (20, 44, 14, 22, "RECURSOS-CHAVE", [
            "Código, testes e\nspecs rastreáveis",
            "Conector local e\ncredenciais restritas",
            "Equipe de produto",
        ], False),
        (34, 44, 22, 44, "PROPOSTA DE VALOR", [
            "Trocar o controle em\npapel por uma visão\nconfiável do pedido",
            "Saber o que falta\nproduzir e o que está\ndisponível para entrega",
            "Reduzir a dependência\ndo “perguntar ao gerente”",
        ], True),
        (56, 66, 16, 22, "RELACIONAMENTO", [
            "Implantação assistida",
            "Treinamento curto\npor perfil",
            "Canal direto com o\nresponsável técnico",
        ], False),
        (56, 44, 16, 22, "CANAIS", [
            "Aplicação web\nresponsiva",
            "Presença na fábrica\ne no celular",
            "WhatsApp e e-mail\npara suporte",
        ], False),
        (72, 44, 25, 44, "SEGMENTOS DE CLIENTES", [
            "3E Ferro e Aço\n(piloto)",
            "Indústrias de pequeno\ne médio porte com\nprodução por setor",
            "Operações que usam\nERP legado e planilhas",
        ], False),
        (3, 20, 47, 22, "ESTRUTURA DE CUSTOS", [
            "Desenvolvimento e evolução do produto",
            "Infraestrutura: hospedagem, banco, túnel e backups",
            "Implantação, treinamento e suporte",
            "Manutenção do conector e do acesso ao legado",
        ], False),
        (50, 20, 47, 22, "FONTES DE RECEITA", [
            "Assinatura mensal por empresa (SaaS)",
            "Implantação única + treinamento",
            "Suporte e evolução contratados",
            "Alternativa: licença interna para o grupo 3E",
        ], False),
    ]

    for x, y, w, h, titulo, itens, destaque in blocos:
        face = CLARO if destaque else BRANCO
        borda = AZUL if destaque else LINHA
        caixa(ax, x, y, w, h, face=face, edge=borda, lw=1.5 if destaque else 1.0, raio=0.6)
        cor_titulo = AZUL if destaque else TEAL
        texto(ax, x + 1.2, y + h - 2.4, titulo, 6.9, cor_titulo, "bold")

        linhas = []
        for item in itens:
            linhas.append("• " + item)
        if h <= 22:
            conteudo = "\n".join(linhas)
            tam = 6.8
            inicio = y + h - 6.6
        else:
            conteudo = "\n\n".join(linhas)
            tam = 7.0
            inicio = y + h - 7.0
        ax.text(
            x + 1.2,
            inicio,
            conteudo,
            fontsize=tam,
            color=CINZA,
            ha="left",
            va="top",
            linespacing=1.72,
            zorder=5,
        )

    # divisórias internas apenas onde não há caixa
    ax.plot([20, 34], [66, 66], color=LINHA, lw=1.1, zorder=1)
    ax.plot([56, 72], [66, 66], color=LINHA, lw=1.1, zorder=1)

    texto(
        ax,
        3,
        14.5,
        "Leitura: o valor está em dar à operação a mesma verdade que o comercial já tem no ERP — sem substituir o Top Gerente.",
        8.0,
        NAVY,
        "bold",
    )

    fig.savefig(SAIDA / "business-model-canvas.png", bbox_inches="tight", facecolor=BRANCO)
    plt.close(fig)


# --------------------------------------------------------------------------- #
# 4. Mapa de empatia consolidado
# --------------------------------------------------------------------------- #
def empatia():
    fig, ax = plt.subplots(figsize=(13, 8.6), dpi=200)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")
    fig.patch.set_facecolor(BRANCO)

    texto(ax, 3, 96, "Mapa de empatia consolidado", 19, NAVY, "bold")
    texto(
        ax,
        3,
        92,
        "Operador (O) · Gerente de Produção (G) · Vendedor (V). Dores e ganhos vêm da entrevista e do diagnóstico de uso.",
        8.4,
        CINZA,
    )

    quadrantes = [
        ("VÊ", AZUL, [
            ("O", "Folha impressa, planilha e\nanotações à mão no pedido"),
            ("G", "Pedidos espalhados, produção\nsem visão consolidada"),
            ("V", "Cliente cobrando prazo sem\nresposta confiável"),
        ]),
        ("OUVE", TEAL, [
            ("O", "“O que falta produzir?” e\n“já pode entregar?”"),
            ("G", "Cobranças do vendedor e do\ncliente sobre atrasos"),
            ("V", "“Meu pedido já ficou pronto?”"),
        ]),
        ("PENSA E SENTE", "#7C3AED", [
            ("O", "Receio de errar a quantidade\ne de perder o registro"),
            ("G", "Sobrecarga por ser o único\nponto de informação"),
            ("V", "Frustração de depender do\ngerente para informar"),
        ]),
        ("FALA E FAZ", VERDE, [
            ("O", "Produz, separa, anota e avisa\nverbalmente o que terminou"),
            ("G", "Pergunta status, confere papel\ne decide prioridade"),
            ("V", "Liga para a produção antes de\nresponder ao cliente"),
        ]),
        ("DORES", VERMELHO, [
            ("O", "Registro inconsistente de\nperdas, pausas e paradas"),
            ("G", "Não sabe em tempo real o que\nestá atrasado ou parado"),
            ("V", "Não consegue ver saldo e\ndisponibilidade sozinho"),
        ]),
        ("GANHOS", AMBAR, [
            ("O", "Fila clara e registro simples\nno celular"),
            ("G", "Painel com alertas, prazos\ne ocorrências"),
            ("V", "Resposta ao cliente sem\nintermediário"),
        ]),
    ]

    w, h = 30.3, 35
    pos = [(3, 50), (35.2, 50), (67.4, 50), (3, 12.5), (35.2, 12.5), (67.4, 12.5)]

    for (titulo, cor, itens), (x, y) in zip(quadrantes, pos):
        caixa(ax, x, y, w, h, face=BRANCO, edge=LINHA, lw=1.1)
        caixa(ax, x, y + h - 5.2, w, 5.2, face=cor, edge=cor, lw=1.1, raio=0.0, z=3)
        texto(ax, x + 2.0, y + h - 2.6, titulo, 8.4, BRANCO, "bold")
        yy = y + h - 9.4
        for persona, frase in itens:
            ax.add_patch(
                plt.Circle((x + 2.9, yy - 0.1), 1.0, facecolor=cor, edgecolor="none", zorder=5)
            )
            texto(ax, x + 2.9, yy - 0.1, persona, 6.4, BRANCO, "bold", ha="center")
            ax.text(
                x + 5.2,
                yy + 0.4,
                frase,
                fontsize=7.6,
                color=CINZA,
                ha="left",
                va="top",
                linespacing=1.45,
                zorder=5,
            )
            yy -= 9.0 + 1.5 * frase.count("\n")

    texto(
        ax,
        3,
        7.2,
        "Leitura: o operador precisa de registro simples; o gerente, de visão e exceção; o vendedor, de autonomia para informar o cliente.",
        8.0,
        NAVY,
        "bold",
    )

    fig.savefig(SAIDA / "mapa-empatia.png", bbox_inches="tight", facecolor=BRANCO)
    plt.close(fig)




# --------------------------------------------------------------------------- #
# 5. Modelo de dados essencial
# --------------------------------------------------------------------------- #
def modelo_dados():
    fig, ax = plt.subplots(figsize=(11, 7.8), dpi=200)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")
    fig.patch.set_facecolor(BRANCO)

    texto(ax, 3, 96, "Modelo de dados essencial", 20, NAVY, "bold")
    texto(ax, 3, 91.8, "14 tabelas e 5 views. O MER completo está em docs/diagramas/mer-banco-pt-v2.png.", 8.8, CINZA)

    def bloco(x, y, w, h, titulo, linhas, cor=AZUL):
        caixa(ax, x, y, w, h, face=BRANCO, edge=LINHA, lw=1.0)
        caixa(ax, x, y + h - 0.9, w, 0.9, face=cor, edge=cor, lw=1.0, raio=0.0, z=3)
        texto(ax, x + 1.4, y + h - 4.2, titulo, 9.4, NAVY, "bold")
        yy = y + h - 7.0
        for linha in linhas:
            texto(ax, x + 1.4, yy, linha, 7.7, CINZA, va="top")
            yy -= 3.3

    texto(ax, 4, 80.5, "IDENTIDADE E CADASTRO", 7.4, TEAL, "bold")
    bloco(4, 62, 21, 16, "usuarios", ["nome · email · senha_hash", "situacao", "N:N perfis e setores"])
    bloco(4, 41, 21, 16, "setores", ["Corte e Dobra", "Telhas · Revenda", "N:N usuarios"])

    texto(ax, 32, 80.5, "COMERCIAL", 7.4, AZUL, "bold")
    bloco(32, 62, 27, 16, "pedidos", ["numero_legado · cliente", "vendedor · status derivado", "previsao = maior prazo"], AZUL)
    bloco(32, 41, 27, 16, "pedidos_itens", ["produto · unidade", "qtd solicitada · setor", "status · prioridade · prazo"], AZUL)

    texto(ax, 66, 82.5, "OPERAÇÃO E ENTREGA", 7.4, TEAL, "bold")
    bloco(66, 67, 30, 13, "apontamentos", ["qtd executada · perda", "pausa · autor · data"], TEAL)
    bloco(66, 53, 30, 13, "ocorrencias", ["tipo · motivo · responsável", "vínculo com item/atividade"], TEAL)
    bloco(66, 39, 30, 13, "entregas", ["qtd entregue · data", "exceção autorizada · autor"], TEAL)

    # relações
    seta(ax, 45.5, 62.0, 45.5, 57.4, cor=AZUL, lw=1.3)
    texto(ax, 46.6, 59.6, "1:N", 7.4, AZUL, "bold")
    seta(ax, 25.4, 49.0, 31.6, 49.0, cor=TEAL, lw=1.3)
    texto(ax, 27.4, 50.2, "1:N", 7.4, TEAL, "bold")
    for destino in (73.5, 59.5, 45.5):
        seta(ax, 59.4, 49.0, 65.6, destino, cor=TEAL, lw=1.1, rad=-0.12)
    texto(ax, 60.6, 42.8, "1:N", 7.4, TEAL, "bold")

    # base
    caixa(ax, 3, 20, 94, 14, face=AREIA, edge=LINHA)
    texto(ax, 4.6, 31.2, "APOIO E RASTREABILIDADE", 7.4, CINZA, "bold")
    pequenos = [
        ("jobs_integracao", "importação, tentativa, erro"),
        ("logs_auditoria", "ação, antes/depois, autor"),
        ("motivos_ocorrencia", "catálogo de causas"),
        ("regras_classificacao", "produto/código → setor"),
    ]
    for i, (titulo, desc) in enumerate(pequenos):
        x = 4.6 + i * 22.8
        texto(ax, x, 27.0, titulo, 8.0, NAVY, "bold")
        texto(ax, x, 23.8, desc, 7.2, CINZA)

    # views
    caixa(ax, 3, 8, 94, 8.5, face="#F0FDF4", edge="#BBE5C8")
    texto(ax, 4.6, 14.6, "VIEWS DE LEITURA", 7.2, VERDE, "bold")
    texto(ax, 4.6, 11.2, "vw_item_saldos · vw_fila_setor · vw_atividades · vw_pedido_resumo · vw_eventos_job_integracao", 7.6, CINZA)

    fig.savefig(SAIDA / "modelo-dados-essencial.png", bbox_inches="tight", facecolor=BRANCO)
    plt.close(fig)


if __name__ == "__main__":
    fluxo()
    arquitetura()
    bmc()
    empatia()
    modelo_dados()
    print("Diagramas gerados em", SAIDA)
