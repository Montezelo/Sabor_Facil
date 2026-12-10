"""Lógica de negócio da aplicação SaborFácil.

Reúne as funcionalidades principais separadas da interface gráfica:
- Normalização de texto (sem sensibilidade a acentos nem maiúsculas/minúsculas)
- Pesquisa por um ou vários ingredientes (modos "qualquer" e "todos") + nome e categoria
- Conversão de doses/porções com formatação inteligente de unidades (g↔kg, ml↔L, q.b.)
- Lista de compras multi-receita com agregação automática de ingredientes e exportação .txt
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
import unicodedata

from models import Ingrediente, MAX_PORCOES, MIN_PORCOES, Receita


@dataclass
class ResultadoPesquisa:
    """Representa uma receita encontrada e os termos de ingrediente correspondentes."""

    receita: Receita
    correspondencias: list[str] = field(default_factory=list)
    total_termos: int = 0

    @property
    def etiqueta_compatibilidade(self) -> str:
        """Texto amigável com a compatibilidade dos ingredientes pesquisados."""
        if self.total_termos == 0:
            return ""
        return f"{len(self.correspondencias)}/{self.total_termos} ingred."


@dataclass
class ItemListaCompras:
    """Representa uma linha agregada da lista de compras."""

    chave: str
    nome: str
    quantidade: float | None
    unidade: str
    origens: list[str] = field(default_factory=list)
    comprado: bool = False

    @property
    def quantidade_formatada(self) -> str:
        """Devolve a quantidade e unidade formatadas de forma legível."""
        return formatar_quantidade(self.quantidade, self.unidade)


def normalizar_texto(texto: str) -> str:
    """Remove acentos, converte para minúsculas e normaliza espaços."""
    if not texto:
        return ""
    decomposto = unicodedata.normalize("NFKD", texto)
    sem_acentos = "".join(ch for ch in decomposto if not unicodedata.combining(ch))
    return " ".join(sem_acentos.lower().split())


def extrair_termos_ingredientes(texto: str) -> list[str]:
    """Separa uma cadeia de ingredientes por vírgula e remove duplicados/vazios."""
    termos_unicos: list[str] = []
    vistos: set[str] = set()
    for parte in texto.split(","):
        limpo = parte.strip()
        normalizado = normalizar_texto(limpo)
        if normalizado and normalizado not in vistos:
            vistos.add(normalizado)
            termos_unicos.append(limpo)
    return termos_unicos


def pesquisar_receitas(
    receitas: list[Receita],
    termo_nome: str = "",
    termos_ingredientes: str = "",
    modo: str = "qualquer",
    categoria: str = "Todas",
) -> list[ResultadoPesquisa]:
    """Filtra e ordena receitas por nome, categoria e lista de ingredientes.

    Args:
        receitas: Coleção completa de receitas.
        termo_nome: Texto opcional a procurar no nome da receita.
        termos_ingredientes: Ingredientes separados por vírgula (ex.: "ovos, tomate").
        modo: "qualquer" (pelo menos 1 ingrediente) ou "todos" (todos os ingredientes).
        categoria: Nome da categoria ou "Todas".
    """
    if modo not in {"qualquer", "todos"}:
        raise ValueError("Modo de pesquisa inválido. Utilize 'qualquer' ou 'todos'.")

    nome_norm = normalizar_texto(termo_nome)
    termos = extrair_termos_ingredientes(termos_ingredientes)
    termos_norm = [(original, normalizar_texto(original)) for original in termos]

    resultados: list[ResultadoPesquisa] = []

    for receita in receitas:
        if categoria and categoria != "Todas" and receita.categoria != categoria:
            continue

        if nome_norm and nome_norm not in normalizar_texto(receita.nome):
            continue

        if not termos_norm:
            resultados.append(ResultadoPesquisa(receita=receita))
            continue

        nomes_ingredientes = [normalizar_texto(ing.nome) for ing in receita.ingredientes]
        correspondencias: list[str] = []
        for original, termo_n in termos_norm:
            if any(termo_n in ing_norm for ing_norm in nomes_ingredientes):
                correspondencias.append(original)

        if modo == "todos" and len(correspondencias) != len(termos_norm):
            continue
        if modo == "qualquer" and not correspondencias:
            continue

        resultados.append(
            ResultadoPesquisa(
                receita=receita,
                correspondencias=correspondencias,
                total_termos=len(termos_norm),
            )
        )

    if termos_norm:
        resultados.sort(
            key=lambda r: (-len(r.correspondencias), normalizar_texto(r.receita.nome))
        )
    else:
        resultados.sort(key=lambda r: normalizar_texto(r.receita.nome))

    return resultados


def validar_porcoes(valor: str | int) -> int:
    """Valida e converte o número de porções introduzido pelo utilizador."""
    if isinstance(valor, bool):
        raise ValueError("Introduza um número inteiro de porções.")

    if isinstance(valor, str):
        texto = valor.strip()
        if not texto:
            raise ValueError("Indique o número de porções pretendido.")
        if not texto.lstrip("+-").isdigit():
            raise ValueError("O número de porções deve ser um número inteiro (ex.: 4).")
        porcoes = int(texto)
    else:
        try:
            porcoes = int(valor)
            if float(valor) != porcoes:
                raise ValueError("O número de porções deve ser um número inteiro.")
        except (TypeError, ValueError) as exc:
            raise ValueError("O número de porções deve ser um número inteiro.") from exc

    if not (MIN_PORCOES <= porcoes <= MAX_PORCOES):
        raise ValueError(
            f"O número de porções deve estar entre {MIN_PORCOES} e {MAX_PORCOES}."
        )
    return porcoes


def _para_unidade_base(quantidade: float | None, unidade: str) -> tuple[float | None, str]:
    """Converte g/kg para g e ml/L para ml para facilitar somas e conversões."""
    if quantidade is None or unidade.lower() == "q.b.":
        return None, "q.b."

    u_lower = unidade.strip().lower()
    if u_lower == "kg":
        return quantidade * 1000.0, "g"
    if u_lower == "g":
        return quantidade, "g"
    if u_lower in {"l", "lt"}:
        return quantidade * 1000.0, "ml"
    if u_lower == "ml":
        return quantidade, "ml"
    return quantidade, unidade.strip()


def converter_quantidade_e_unidade(
    quantidade: float | None,
    unidade: str,
) -> tuple[float | None, str]:
    """Ajusta automaticamente unidades métricas para a escala mais legível.

    Exemplos:
        1000 g  -> 1 kg
        1500 ml -> 1,5 L
        0,5 kg  -> 500 g
        q.b.    -> q.b.
    """
    if quantidade is None or unidade.strip().lower() == "q.b.":
        return None, "q.b."

    qtd_base, unid_base = _para_unidade_base(quantidade, unidade)
    if qtd_base is None:
        return None, "q.b."

    if unid_base == "g" and qtd_base >= 1000.0:
        return round(qtd_base / 1000.0, 3), "kg"
    if unid_base == "ml" and qtd_base >= 1000.0:
        return round(qtd_base / 1000.0, 3), "L"
    return round(qtd_base, 2), unid_base


def formatar_numero(valor: float) -> str:
    """Formata um número decimal sem zeros desnecessários e com vírgula portuguesa."""
    arredondado = round(valor, 2)
    if arredondado == int(arredondado):
        return str(int(arredondado))
    texto = f"{arredondado:.2f}".rstrip("0").rstrip(".")
    return texto.replace(".", ",")


def formatar_quantidade(quantidade: float | None, unidade: str) -> str:
    """Devolve uma string limpa como '250 g', '1,5 L' ou 'q.b.'."""
    if quantidade is None or unidade.strip().lower() == "q.b.":
        return "q.b."
    return f"{formatar_numero(quantidade)} {unidade}"


def converter_ingredientes_porcoes(
    receita: Receita,
    porcoes_alvo: int,
) -> list[Ingrediente]:
    """Recalcula todos os ingredientes de uma receita para o número de porções desejado."""
    porcoes_validas = validar_porcoes(porcoes_alvo)
    fator = porcoes_validas / receita.porcoes

    convertidos: list[Ingrediente] = []
    for ing in receita.ingredientes:
        if ing.quantidade is None or ing.unidade == "q.b.":
            convertidos.append(Ingrediente(nome=ing.nome, quantidade=None, unidade="q.b."))
        else:
            nova_qtd, nova_unid = converter_quantidade_e_unidade(
                ing.quantidade * fator,
                ing.unidade,
            )
            convertidos.append(
                Ingrediente(nome=ing.nome, quantidade=nova_qtd, unidade=nova_unid)
            )
    return convertidos


class ListaCompras:
    """Gere uma lista de compras multi-receita com agregação automática de ingredientes."""

    def __init__(self) -> None:
        # Mapeia id da receita -> (Receita, número de porções escolhido)
        self._selecoes: dict[str, tuple[Receita, int]] = {}
        # Conjunto de chaves de ingredientes marcados como "já tenho em casa / comprado"
        self._marcados: set[str] = set()

    @property
    def selecoes(self) -> list[tuple[Receita, int]]:
        """Devolve a lista de receitas atualmente incluídas com as respetivas porções."""
        return list(self._selecoes.values())

    @property
    def total_receitas(self) -> int:
        return len(self._selecoes)

    def adicionar_receita(self, receita: Receita, porcoes: int) -> None:
        """Adiciona uma receita (ou atualiza as suas porções) na lista de compras."""
        porcoes_validas = validar_porcoes(porcoes)
        self._selecoes[receita.id] = (receita, porcoes_validas)

    def atualizar_receita_se_presente(self, receita: Receita) -> None:
        """Atualiza os dados da receita caso já faça parte da lista de compras."""
        if receita.id in self._selecoes:
            _, porcoes = self._selecoes[receita.id]
            self._selecoes[receita.id] = (receita, porcoes)

    def remover_receita(self, receita_id: str) -> None:
        """Remove uma receita da lista de compras."""
        self._selecoes.pop(receita_id, None)
        chaves_ativas = {item.chave for item in self.gerar_itens()}
        self._marcados.intersection_update(chaves_ativas)

    def limpar(self) -> None:
        """Limpa todas as receitas e marcações da lista de compras."""
        self._selecoes.clear()
        self._marcados.clear()

    def desmarcar_todos(self) -> None:
        """Remove a marcação de 'já tenho em casa' de todos os itens."""
        self._marcados.clear()

    def alternar_marcado(self, chave: str) -> bool:
        """Alterna o estado de um item e devolve o novo estado booleano."""
        if chave in self._marcados:
            self._marcados.remove(chave)
            return False
        self._marcados.add(chave)
        return True

    def definir_marcado(self, chave: str, estado: bool) -> None:
        """Define explicitamente se um item está marcado."""
        if estado:
            self._marcados.add(chave)
        else:
            self._marcados.discard(chave)

    def gerar_itens(self) -> list[ItemListaCompras]:
        """Agrega ingredientes de todas as receitas selecionadas.

        Ingredientes com o mesmo nome (ignorando acentos e maiúsculas) e unidades
        compatíveis (ex.: g + kg, ml + L, ou unidades idênticas) são somados
        automaticamente.
        """
        agregados: dict[str, dict[str, object]] = {}

        for receita, porcoes in self._selecoes.values():
            ingredientes_escalados = converter_ingredientes_porcoes(receita, porcoes)
            etiqueta_origem = f"{receita.nome} ({porcoes} {'porção' if porcoes == 1 else 'porções'})"

            for ing in ingredientes_escalados:
                nome_norm = normalizar_texto(ing.nome)
                qtd_base, unid_base = _para_unidade_base(ing.quantidade, ing.unidade)
                chave = f"{nome_norm}|{unid_base.lower()}"

                if chave not in agregados:
                    agregados[chave] = {
                        "nome": ing.nome,
                        "quantidade_base": qtd_base,
                        "unidade_base": unid_base,
                        "origens": [etiqueta_origem],
                    }
                else:
                    registo = agregados[chave]
                    if qtd_base is not None and registo["quantidade_base"] is not None:
                        registo["quantidade_base"] = float(registo["quantidade_base"]) + qtd_base
                    origens = registo["origens"]
                    assert isinstance(origens, list)
                    if etiqueta_origem not in origens:
                        origens.append(etiqueta_origem)

        itens: list[ItemListaCompras] = []
        for chave, dados in agregados.items():
            qtd_final, unid_final = converter_quantidade_e_unidade(
                dados["quantidade_base"],  # type: ignore[arg-type]
                str(dados["unidade_base"]),
            )
            itens.append(
                ItemListaCompras(
                    chave=chave,
                    nome=str(dados["nome"]),
                    quantidade=qtd_final,
                    unidade=unid_final,
                    origens=list(dados["origens"]),  # type: ignore[arg-type]
                    comprado=chave in self._marcados,
                )
            )

        itens.sort(key=lambda item: normalizar_texto(item.nome))
        return itens

    def exportar_texto(self, incluir_marcados: bool = True) -> str:
        """Gera uma representação em texto simples pronta a guardar em .txt."""
        linhas: list[str] = [
            "========================================",
            "       SABORFÁCIL — LISTA DE COMPRAS    ",
            "========================================",
            f"Gerada em: {datetime.now().strftime('%d/%m/%Y %H:%M')}",
            "",
        ]

        if not self._selecoes:
            linhas.append("A lista de compras está vazia.")
            return "\n".join(linhas) + "\n"

        linhas.append("RECEITAS INCLUÍDAS:")
        for receita, porcoes in self._selecoes.values():
            sufixo = "porção" if porcoes == 1 else "porções"
            linhas.append(f"  - {receita.nome} ({porcoes} {sufixo})")
        linhas.append("")

        itens = self.gerar_itens()
        por_comprar = [item for item in itens if not item.comprado]
        ja_em_casa = [item for item in itens if item.comprado]

        linhas.append(f"POR COMPRAR ({len(por_comprar)}):")
        if por_comprar:
            for item in por_comprar:
                linhas.append(f"  [ ] {item.nome} — {item.quantidade_formatada}")
        else:
            linhas.append("  (Todos os ingredientes estão marcados como já disponíveis!)")

        if incluir_marcados and ja_em_casa:
            linhas.append("")
            linhas.append(f"JÁ TENHO EM CASA ({len(ja_em_casa)}):")
            for item in ja_em_casa:
                linhas.append(f"  [x] {item.nome} — {item.quantidade_formatada}")

        linhas.append("")
        return "\n".join(linhas)

    def guardar_ficheiro_txt(
        self,
        caminho: Path,
        incluir_marcados: bool = True,
    ) -> None:
        """Guarda a lista de compras formatada num ficheiro .txt."""
        conteudo = self.exportar_texto(incluir_marcados=incluir_marcados)
        Path(caminho).write_text(conteudo, encoding="utf-8")
