"""Roda tudo: coleta os mercados, lê os encartes, compara e gera os dados do app.

Uso:  python -m coletor.rodar            (todos os mercados)
      MERCADOS=tenda python -m coletor.rodar
"""
import os
import sys
import traceback
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import hashlib
import re

from . import amigao, assai, atacadao, comparar, condor, ler_encartes, lejon, maxatac, muffato
from .comum import DADOS, RAIZ, agora_br, ler_json, log, salvar_json, sem_acento

COLETORES = {"muffato": muffato, "atacadao": atacadao, "amigao": amigao, "condor": condor,
             "assai": assai, "lejon": lejon, "max": maxatac}
SO_ENCARTE = {"assai", "lejon", "max"}  # não vendem online: o preço vem só do encarte


LOCAIS_CHAVES = [
    RAIZ / "chaves.env",
    RAIZ.parent / "ondecompro" / "chaves.env",   # a mesma chave do OndeCompro de Ubatuba
    Path.home() / "Desktop" / "Canal Ocean" / "chaves.env",
    Path.home() / "OneDrive" / "Desktop" / "Canal Ocean" / "chaves.env",
    Path.home() / "chaves.env",
]
NOMES_CHAVE_CLAUDE = ("ANTHROPIC_API_KEY", "CLAUDE_API_KEY", "ANTHROPIC_KEY", "CLAUDE_KEY")
NOMES_CHAVE_GEMINI = ("GEMINI_API_KEY", "GOOGLE_API_KEY", "GEMINI_KEY")


def carregar_chaves():
    """Lê o chaves.env (nunca mostra os valores). Aceita a chave do Claude com nomes comuns."""
    extra = os.getenv("CHAVES_ENV")
    for caminho in ([Path(extra)] if extra else []) + LOCAIS_CHAVES:
        if caminho.exists():
            for linha in caminho.read_text(encoding="utf-8-sig").splitlines():
                linha = linha.strip()
                if linha.lower().startswith("export "):
                    linha = linha[7:]
                if linha and not linha.startswith("#") and "=" in linha:
                    k, v = linha.split("=", 1)
                    os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
            break
    if not os.getenv("GEMINI_API_KEY"):
        for nome in NOMES_CHAVE_GEMINI[1:]:
            if os.getenv(nome):
                os.environ["GEMINI_API_KEY"] = os.environ[nome]
                break
    if not os.getenv("ANTHROPIC_API_KEY"):
        for nome in NOMES_CHAVE_CLAUDE[1:]:
            if os.getenv(nome):
                os.environ["ANTHROPIC_API_KEY"] = os.environ[nome]
                break


def aplicar_encartes(brutos, promos):
    """Oferta de encarte vale como preço do mercado durante a validade (quando não tem condição especial)."""
    por_id = {p["id"]: p for lista in brutos.values() for p in lista}
    for of in promos:
        p = por_id.get(of.get("id"))
        if not p or not of.get("preco"):
            continue
        preco = float(of["preco"])
        if preco >= p["preco"]:
            continue
        p["promo"] = {"preco": preco, "tipo": "Encarte", "ate": of.get("fim") or of.get("periodo"),
                      "preco_de": p["preco"], "condicao": of.get("condicao")}
        if not of.get("condicao"):
            p["preco"] = preco


def _real(cond):
    """Condição que muda o preço (a partir de 3 un, no app...). "Preço por kg" é só a unidade."""
    c = (cond or "").strip().lower()
    so_unidade = ("kg", "quilo", "100g", "cada", "unidade", "und", "un.", "bdj", "bandeja", "pct", "peça")
    return bool(c) and not any(u in c for u in so_unidade)


def produtos_do_encarte(promos, mercado):
    """Para quem só tem encarte: cada oferta lida vira um produto, para comparar com os outros mercados.
    Quando o encarte tem dois preços do mesmo produto (normal e "a partir de 3 un" / "no app"),
    o preço normal é o que conta e o outro vira aviso."""
    grupos = {}
    for of in promos:
        if of.get("m") != mercado or not of.get("preco"):
            continue
        partes = [of.get("produto") or ""]
        base = sem_acento(partes[0]).lower()
        for extra in (of.get("marca"), of.get("tamanho")):
            if extra and sem_acento(extra).lower() not in base:
                partes.append(extra)
        nome = re.sub(r"\s+", " ", " ".join(partes)).strip()
        if not nome:
            continue
        chave = hashlib.md5(sem_acento(nome).lower().encode()).hexdigest()[:12]
        of["id"] = f"{mercado}:enc:{chave}"  # liga a oferta do encarte ao item no app
        grupos.setdefault(chave, (nome, []))[1].append(of)
    saida = []
    for chave, (nome, ofs) in grupos.items():
        normais = [o for o in ofs if not _real(o.get("condicao"))]
        of = normais[0] if normais else ofs[0]
        outros = [(float(o["preco"]), o.get("condicao").strip()) for o in ofs
                  if _real(o.get("condicao")) and float(o["preco"]) < float(of["preco"])]
        for o in ofs:  # preço de clube/cartão/app lido à parte
            if o.get("preco_clube") and float(o["preco_clube"]) < float(of["preco"]):
                outros.append((float(o["preco_clube"]), (o.get("clube") or "clube").strip()))
        outros = sorted(set(outros))
        aviso = " · ".join(f"{c[0].upper() + c[1:]}: R$ {p:.2f}".replace(".", ",") for p, c in outros) or None
        cond = (of.get("condicao") or "").lower()
        por_kg = "kg" in cond or (of.get("tamanho") or "").strip().lower() in ("kg", "1kg", "o kg")
        promo = {"preco": float(of["preco"]), "tipo": "Encarte", "ate": of.get("fim") or of.get("periodo"),
                 "preco_de": float(of["preco_normal"]) if of.get("preco_normal") else None,
                 "condicao": of.get("condicao") if _real(of.get("condicao")) else None}
        foto = next((o.get("foto") for o in ofs if o.get("foto")), None)
        saida.append({
            "mercado": mercado, "id": f"{mercado}:enc:{chave}", "nome": nome, "marca": of.get("marca"),
            "ean": None, "preco": float(of["preco"]), "atacado": [], "promo": promo, "categoria": "Encarte",
            "unidade": "kg" if por_kg else None, "url": of.get("img"), "foto": foto, "disponivel": True,
            "encarte": True, "aviso": aviso,
        })
    return saida


def main():
    carregar_chaves()
    escolhidos = [m.strip() for m in os.getenv("MERCADOS", ",".join(COLETORES)).split(",") if m.strip()]
    brutos, encartes, falhas = {}, [], []
    relatorio = {"quando": agora_br().strftime("%d/%m/%Y %H:%M"), "mercados": {}}

    def coletar_um(m):
        mod = COLETORES[m]
        log(f"Coletando {m}…")
        produtos = mod.coletar()
        salvar_json(DADOS / f"bruto_{m}.json", produtos)
        try:
            encs = mod.encartes()
        except Exception:
            traceback.print_exc()
            encs = []
        return produtos, encs

    # os mercados são sites diferentes, então coletamos todos ao mesmo tempo
    with ThreadPoolExecutor(max_workers=len(escolhidos) or 1) as pool:
        tarefas = {pool.submit(coletar_um, m): m for m in escolhidos}
        for t in as_completed(tarefas):
            m = tarefas[t]
            try:
                brutos[m], encs = t.result()
                encartes += encs
                log(f"{m}: {len(brutos[m])} produtos")
                relatorio["mercados"][m] = {"produtos": len(brutos[m]), "encartes": len(encs)}
            except Exception:
                traceback.print_exc()
                falhas.append(m)
                relatorio["mercados"][m] = {"produtos": 0, "erro": traceback.format_exc()[-700:]}
                antigo = ler_json(DADOS / f"bruto_{m}.json")
                if antigo:
                    log(f"{m}: usando a coleta anterior")
                    brutos[m] = antigo
    promos = ler_encartes.processar(encartes, brutos)
    aplicar_encartes(brutos, promos)
    for m in SO_ENCARTE & set(escolhidos):
        brutos[m] = produtos_do_encarte(promos, m)
        log(f"{m}: {len(brutos[m])} ofertas lidas do encarte")
    for m in SO_ENCARTE & set(escolhidos):
        relatorio["mercados"].setdefault(m, {})["ofertas_do_encarte"] = len(brutos.get(m) or [])
    # relatório da coleta (vai junto com o histórico para o GitHub: dá para ver o que falhou sem abrir o Actions)
    salvar_json(DADOS / "relatorio_coleta.json", relatorio)
    comparar.gerar(brutos, encartes, promos)
    if falhas:
        log(f"Atenção: falha na coleta de {', '.join(falhas)}")
        if len(falhas) == len(escolhidos):
            sys.exit(1)


if __name__ == "__main__":
    main()
