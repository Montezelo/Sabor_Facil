"""Persistência de receitas em ficheiro JSON local.

Inclui leitura tolerante a registos corrompidos individuais, escrita atómica
para evitar corrupção de dados e geração automática de identificadores únicos.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
import unicodedata

from models import Receita

CAMINHO_RECEITAS_PADRAO = Path(__file__).resolve().parent / "data" / "receitas.json"


class ErroArmazenamento(Exception):
    """Exceção levantada quando ocorre um problema ao ler ou gravar o ficheiro de dados."""


def carregar_receitas(
    caminho: Path = CAMINHO_RECEITAS_PADRAO,
) -> tuple[list[Receita], list[str]]:
    """Carrega receitas a partir de um ficheiro JSON.

    Devolve um tuplo `(receitas_validas, avisos)` para que a aplicação possa
    informar o utilizador sem encerrar inesperadamente caso algum registo
    esteja incompleto.
    """
    caminho = Path(caminho)
    if not caminho.exists():
        return [], [
            f"Ficheiro '{caminho.name}' não encontrado. A aplicação foi iniciada com uma lista vazia."
        ]

    try:
        conteudo = caminho.read_text(encoding="utf-8")
        dados = json.loads(conteudo)
    except json.JSONDecodeError as exc:
        raise ErroArmazenamento(
            f"O ficheiro '{caminho.name}' contém JSON inválido (linha {exc.lineno})."
        ) from exc
    except OSError as exc:
        raise ErroArmazenamento(
            f"Não foi possível ler o ficheiro '{caminho.name}': {exc}"
        ) from exc

    if not isinstance(dados, list):
        raise ErroArmazenamento(
            f"Formato inesperado em '{caminho.name}': era esperada uma lista de receitas."
        )

    receitas: list[Receita] = []
    avisos: list[str] = []
    ids_vistos: set[str] = set()

    for indice, item in enumerate(dados, start=1):
        try:
            receita = Receita.from_dict(item)
        except ValueError as exc:
            avisos.append(f"Registo #{indice} ignorado por erro de validação: {exc}")
            continue

        if receita.id in ids_vistos:
            novo_id = gerar_id_unico(receita.nome, receitas)
            avisos.append(
                f"ID duplicado '{receita.id}' na receita '{receita.nome}'; ajustado para '{novo_id}'."
            )
            receita.id = novo_id

        ids_vistos.add(receita.id)
        receitas.append(receita)

    return receitas, avisos


def guardar_receitas(
    receitas: list[Receita],
    caminho: Path = CAMINHO_RECEITAS_PADRAO,
) -> None:
    """Guarda todas as receitas no ficheiro JSON usando escrita atómica."""
    caminho = Path(caminho)
    try:
        caminho.parent.mkdir(parents=True, exist_ok=True)
        dados = [receita.to_dict() for receita in receitas]
        texto = json.dumps(dados, ensure_ascii=False, indent=2) + "\n"

        ficheiro_temporario = caminho.with_suffix(caminho.suffix + ".tmp")
        ficheiro_temporario.write_text(texto, encoding="utf-8")
        os.replace(ficheiro_temporario, caminho)
    except OSError as exc:
        raise ErroArmazenamento(
            f"Não foi possível guardar o ficheiro '{caminho.name}': {exc}"
        ) from exc


def gerar_id_unico(nome: str, existentes: list[Receita]) -> str:
    """Gera um identificador legível (slug) único para uma nova receita."""
    sem_acentos = unicodedata.normalize("NFKD", nome)
    apenas_ascii = "".join(ch for ch in sem_acentos if not unicodedata.combining(ch))
    base = re.sub(r"[^a-z0-9]+", "-", apenas_ascii.lower()).strip("-")
    if not base:
        base = "receita"

    ids_existentes = {r.id for r in existentes}
    if base not in ids_existentes:
        return base

    contador = 2
    while f"{base}-{contador}" in ids_existentes:
        contador += 1
    return f"{base}-{contador}"
