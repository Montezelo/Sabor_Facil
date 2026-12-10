"""Modelos de dados da aplicação SaborFácil.

Define as estruturas principais (`Ingrediente` e `Receita`), as constantes
de categorias/unidades e a validação de dados de entrada para garantir que
valores inválidos são rejeitados com mensagens claras em português.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import math
from typing import Any

CATEGORIAS: tuple[str, ...] = (
    "Entradas",
    "Pratos Principais",
    "Vegetariano",
    "Sobremesas",
)

DIFICULDADES: tuple[str, ...] = (
    "Fácil",
    "Média",
    "Difícil",
)

UNIDADES_PADRAO: tuple[str, ...] = (
    "g",
    "kg",
    "ml",
    "L",
    "unid.",
    "c. sopa",
    "c. chá",
    "chávena",
    "dente",
    "ramo",
    "fatia",
    "q.b.",
)

MIN_PORCOES = 1
MAX_PORCOES = 100


@dataclass
class Ingrediente:
    """Representa um ingrediente de uma receita com quantidade e unidade."""

    nome: str
    quantidade: float | None
    unidade: str

    def __post_init__(self) -> None:
        self.nome = str(self.nome).strip()
        if not self.nome:
            raise ValueError("O nome do ingrediente não pode estar vazio.")

        self.unidade = str(self.unidade).strip()
        if not self.unidade:
            raise ValueError(f"A unidade do ingrediente '{self.nome}' não pode estar vazia.")

        if self.unidade.lower() in {"q.b.", "qb", "q.b"}:
            self.unidade = "q.b."
            self.quantidade = None
            return

        if self.quantidade is None:
            raise ValueError(
                f"O ingrediente '{self.nome}' precisa de uma quantidade numérica (ou unidade 'q.b.')."
            )

        try:
            valor = float(self.quantidade)
        except (TypeError, ValueError) as exc:
            raise ValueError(
                f"A quantidade do ingrediente '{self.nome}' deve ser um número válido."
            ) from exc

        if not math.isfinite(valor) or valor <= 0:
            raise ValueError(
                f"A quantidade do ingrediente '{self.nome}' deve ser maior que zero."
            )

        self.quantidade = valor

    def to_dict(self) -> dict[str, Any]:
        """Converte o ingrediente num dicionário pronto para serialização JSON."""
        return {
            "nome": self.nome,
            "quantidade": self.quantidade,
            "unidade": self.unidade,
        }

    @classmethod
    def from_dict(cls, dados: dict[str, Any]) -> Ingrediente:
        """Cria um `Ingrediente` a partir de um dicionário validado."""
        if not isinstance(dados, dict):
            raise ValueError("Cada ingrediente deve ser um objeto com nome, quantidade e unidade.")
        return cls(
            nome=dados.get("nome", ""),
            quantidade=dados.get("quantidade"),
            unidade=dados.get("unidade", ""),
        )


@dataclass
class Receita:
    """Representa uma receita completa na coleção SaborFácil."""

    id: str
    nome: str
    categoria: str
    porcoes: int
    tempo_minutos: int
    dificuldade: str
    ingredientes: list[Ingrediente]
    passos: list[str]
    notas: str = ""

    def __post_init__(self) -> None:
        self.id = str(self.id).strip()
        if not self.id:
            raise ValueError("O identificador da receita não pode estar vazio.")

        self.nome = str(self.nome).strip()
        if not self.nome:
            raise ValueError("O nome da receita não pode estar vazio.")

        self.categoria = str(self.categoria).strip()
        if self.categoria not in CATEGORIAS:
            raise ValueError(
                f"Categoria inválida: '{self.categoria}'. "
                f"Escolha uma das seguintes: {', '.join(CATEGORIAS)}."
            )

        self.dificuldade = str(self.dificuldade).strip()
        if self.dificuldade not in DIFICULDADES:
            raise ValueError(
                f"Dificuldade inválida: '{self.dificuldade}'. "
                f"Escolha uma das seguintes: {', '.join(DIFICULDADES)}."
            )

        if isinstance(self.porcoes, bool):
            raise ValueError("O número de porções deve ser um número inteiro.")
        try:
            porcoes_int = int(self.porcoes)
            if float(self.porcoes) != porcoes_int:
                raise ValueError("O número de porções deve ser um número inteiro.")
        except (TypeError, ValueError) as exc:
            raise ValueError("O número de porções deve ser um número inteiro.") from exc

        if not (MIN_PORCOES <= porcoes_int <= MAX_PORCOES):
            raise ValueError(
                f"O número de porções deve estar entre {MIN_PORCOES} e {MAX_PORCOES}."
            )
        self.porcoes = porcoes_int

        if isinstance(self.tempo_minutos, bool):
            raise ValueError("O tempo de preparação deve ser um número inteiro de minutos.")
        try:
            tempo_int = int(self.tempo_minutos)
            if float(self.tempo_minutos) != tempo_int:
                raise ValueError("O tempo de preparação deve ser um número inteiro de minutos.")
        except (TypeError, ValueError) as exc:
            raise ValueError(
                "O tempo de preparação deve ser um número inteiro de minutos."
            ) from exc

        if tempo_int <= 0 or tempo_int > 1440:
            raise ValueError("O tempo de preparação deve estar entre 1 e 1440 minutos.")
        self.tempo_minutos = tempo_int

        if not isinstance(self.ingredientes, list) or not self.ingredientes:
            raise ValueError("A receita deve ter pelo menos um ingrediente.")

        ingredientes_validados: list[Ingrediente] = []
        for item in self.ingredientes:
            if isinstance(item, Ingrediente):
                ingredientes_validados.append(item)
            elif isinstance(item, dict):
                ingredientes_validados.append(Ingrediente.from_dict(item))
            else:
                raise ValueError("Lista de ingredientes contém um formato inválido.")
        self.ingredientes = ingredientes_validados

        if not isinstance(self.passos, list):
            raise ValueError("Os passos de preparação devem ser uma lista de instruções.")

        passos_limpos = [str(p).strip() for p in self.passos if str(p).strip()]
        if not passos_limpos:
            raise ValueError("A receita deve ter pelo menos um passo de preparação.")
        self.passos = passos_limpos

        self.notas = str(self.notas or "").strip()

    def to_dict(self) -> dict[str, Any]:
        """Converte a receita num dicionário pronto para serialização JSON."""
        return {
            "id": self.id,
            "nome": self.nome,
            "categoria": self.categoria,
            "porcoes": self.porcoes,
            "tempo_minutos": self.tempo_minutos,
            "dificuldade": self.dificuldade,
            "ingredientes": [ing.to_dict() for ing in self.ingredientes],
            "passos": list(self.passos),
            "notas": self.notas,
        }

    @classmethod
    def from_dict(cls, dados: dict[str, Any]) -> Receita:
        """Cria uma `Receita` a partir de um dicionário validado."""
        if not isinstance(dados, dict):
            raise ValueError("Os dados da receita têm um formato inválido.")
        return cls(
            id=dados.get("id", ""),
            nome=dados.get("nome", ""),
            categoria=dados.get("categoria", ""),
            porcoes=dados.get("porcoes", 0),
            tempo_minutos=dados.get("tempo_minutos", 0),
            dificuldade=dados.get("dificuldade", ""),
            ingredientes=[
                Ingrediente.from_dict(item)
                for item in (dados.get("ingredientes") or [])
            ],
            passos=dados.get("passos") or [],
            notas=dados.get("notas", ""),
        )
