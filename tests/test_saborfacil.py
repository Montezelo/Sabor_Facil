"""Testes unitários da aplicação SaborFácil (usando unittest da biblioteca padrão).

Execução a partir da raiz do projeto:
    python -m unittest discover -s tests -v
"""

from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

from logic import (
    ListaCompras,
    converter_ingredientes_porcoes,
    converter_quantidade_e_unidade,
    formatar_quantidade,
    normalizar_texto,
    pesquisar_receitas,
    validar_porcoes,
)
from models import Ingrediente, Receita
from storage import (
    CAMINHO_RECEITAS_PADRAO,
    ErroArmazenamento,
    carregar_receitas,
    gerar_id_unico,
    guardar_receitas,
)


def _receita_exemplo(
    receita_id: str = "omelete-simples",
    nome: str = "Omelete Simples",
    categoria: str = "Vegetariano",
    porcoes: int = 2,
    ingredientes: list[Ingrediente] | None = None,
) -> Receita:
    return Receita(
        id=receita_id,
        nome=nome,
        categoria=categoria,
        porcoes=porcoes,
        tempo_minutos=10,
        dificuldade="Fácil",
        ingredientes=ingredientes
        or [
            Ingrediente("Ovos", 4, "unid."),
            Ingrediente("Azeite", 20, "ml"),
            Ingrediente("Sal", None, "q.b."),
        ],
        passos=["Bater os ovos.", "Cozinhar numa frigideira."],
        notas="Servir quente.",
    )


class TestModelos(unittest.TestCase):
    def test_ingrediente_valido_e_qb(self) -> None:
        ing = Ingrediente("Farinha", 250, "g")
        self.assertEqual(ing.quantidade, 250.0)
        self.assertEqual(ing.unidade, "g")

        sal = Ingrediente("Sal", 99, "qb")
        self.assertIsNone(sal.quantidade)
        self.assertEqual(sal.unidade, "q.b.")

    def test_ingrediente_invalido_levanta_erro(self) -> None:
        with self.assertRaises(ValueError):
            Ingrediente("", 100, "g")
        with self.assertRaises(ValueError):
            Ingrediente("Açúcar", -50, "g")
        with self.assertRaises(ValueError):
            Ingrediente("Açúcar", 0, "g")
        with self.assertRaises(ValueError):
            Ingrediente("Leite", None, "ml")

    def test_receita_validacao(self) -> None:
        r = _receita_exemplo()
        copia = Receita.from_dict(r.to_dict())
        self.assertEqual(copia, r)

        with self.assertRaises(ValueError):
            _receita_exemplo(porcoes=0)
        with self.assertRaises(ValueError):
            _receita_exemplo(categoria="Inexistente")


class TestArmazenamento(unittest.TestCase):
    def test_dataset_inicial_carrega_sem_avisos(self) -> None:
        receitas, avisos = carregar_receitas(CAMINHO_RECEITAS_PADRAO)
        self.assertEqual(avisos, [])
        self.assertGreaterEqual(len(receitas), 15)
        categorias_presentes = {r.categoria for r in receitas}
        self.assertEqual(
            categorias_presentes,
            {"Entradas", "Pratos Principais", "Vegetariano", "Sobremesas"},
        )

    def test_guardar_e_carregar_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            caminho = Path(tmp) / "receitas_teste.json"
            originais = [_receita_exemplo()]
            guardar_receitas(originais, caminho)
            carregadas, avisos = carregar_receitas(caminho)
            self.assertEqual(avisos, [])
            self.assertEqual(carregadas, originais)

    def test_ficheiro_inexistente_e_json_corrompido(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            inexistente = Path(tmp) / "nao_existe.json"
            receitas, avisos = carregar_receitas(inexistente)
            self.assertEqual(receitas, [])
            self.assertTrue(len(avisos) == 1)

            corrompido = Path(tmp) / "corrompido.json"
            corrompido.write_text("{json invalido", encoding="utf-8")
            with self.assertRaises(ErroArmazenamento):
                carregar_receitas(corrompido)

    def test_registo_invalido_individual_e_ignorado_com_aviso(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            caminho = Path(tmp) / "misto.json"
            guardar_receitas([_receita_exemplo()], caminho)
            # Anexa um registo inválido manualmente
            conteudo = caminho.read_text(encoding="utf-8").strip()[:-1]
            conteudo += ', {"id": "quebrada", "nome": ""}]'
            caminho.write_text(conteudo, encoding="utf-8")

            receitas, avisos = carregar_receitas(caminho)
            self.assertEqual(len(receitas), 1)
            self.assertEqual(len(avisos), 1)

    def test_gerar_id_unico(self) -> None:
        existentes = [_receita_exemplo(receita_id="bacalhau-a-bras", nome="Bacalhau à Brás")]
        self.assertEqual(gerar_id_unico("Bacalhau à Brás", existentes), "bacalhau-a-bras-2")
        self.assertEqual(gerar_id_unico("Arroz Doce", existentes), "arroz-doce")


class TestLogicaPesquisaEConversao(unittest.TestCase):
    def setUp(self) -> None:
        self.receitas, _ = carregar_receitas(CAMINHO_RECEITAS_PADRAO)

    def test_normalizacao_remove_acentos(self) -> None:
        self.assertEqual(normalizar_texto("  Açúcar   Mascavado "), "acucar mascavado")
        self.assertEqual(normalizar_texto("Bacalhau à Brás"), "bacalhau a bras")

    def test_pesquisa_multiplos_ingredientes_modos(self) -> None:
        res_todos = pesquisar_receitas(
            self.receitas,
            termos_ingredientes="ovos, cebola, bacalhau",
            modo="todos",
        )
        self.assertEqual([r.receita.id for r in res_todos], ["bacalhau-a-bras"])

        res_qualquer = pesquisar_receitas(
            self.receitas,
            termos_ingredientes="bacalhau, espinafres",
            modo="qualquer",
        )
        ids = {r.receita.id for r in res_qualquer}
        self.assertIn("bacalhau-a-bras", ids)
        self.assertIn("caril-de-grao-de-bico-e-espinafres", ids)

    def test_pesquisa_sem_acentos_e_por_categoria(self) -> None:
        res = pesquisar_receitas(
            self.receitas,
            termos_ingredientes="acucar",
            categoria="Sobremesas",
        )
        self.assertGreaterEqual(len(res), 3)
        self.assertTrue(all(r.receita.categoria == "Sobremesas" for r in res))

    def test_conversao_porcoes_e_unidades(self) -> None:
        receita = _receita_exemplo(
            porcoes=2,
            ingredientes=[
                Ingrediente("Batata", 600, "g"),
                Ingrediente("Leite", 600, "ml"),
                Ingrediente("Sal", None, "q.b."),
            ],
        )
        convertidos = converter_ingredientes_porcoes(receita, 4)
        self.assertEqual(convertidos[0].quantidade, 1.2)
        self.assertEqual(convertidos[0].unidade, "kg")
        self.assertEqual(convertidos[1].quantidade, 1.2)
        self.assertEqual(convertidos[1].unidade, "L")
        self.assertIsNone(convertidos[2].quantidade)
        self.assertEqual(convertidos[2].unidade, "q.b.")

        self.assertEqual(converter_quantidade_e_unidade(0.5, "kg"), (500.0, "g"))
        self.assertEqual(formatar_quantidade(1.5, "L"), "1,5 L")
        self.assertEqual(formatar_quantidade(None, "q.b."), "q.b.")

    def test_validar_porcoes_rejeita_entradas_invalidas(self) -> None:
        self.assertEqual(validar_porcoes("6"), 6)
        for invalido in ("", "abc", "0", "-4", "150", "2.5"):
            with self.assertRaises(ValueError):
                validar_porcoes(invalido)


class TestListaCompras(unittest.TestCase):
    def test_agregacao_multi_receita_e_unidades_compativeis(self) -> None:
        r1 = _receita_exemplo(
            receita_id="r1",
            nome="Receita 1",
            porcoes=2,
            ingredientes=[
                Ingrediente("Farinha", 600, "g"),
                Ingrediente("Ovos", 2, "unid."),
                Ingrediente("Sal", None, "q.b."),
            ],
        )
        r2 = _receita_exemplo(
            receita_id="r2",
            nome="Receita 2",
            porcoes=2,
            ingredientes=[
                Ingrediente("farinha", 0.5, "kg"),
                Ingrediente("Ovos", 3, "unid."),
                Ingrediente("Sal", None, "q.b."),
            ],
        )

        lista = ListaCompras()
        lista.adicionar_receita(r1, 2)
        lista.adicionar_receita(r2, 4)  # dobra r2 -> 1 kg farinha + 6 ovos

        itens = {item.nome.lower(): item for item in lista.gerar_itens()}
        self.assertEqual(itens["farinha"].quantidade_formatada, "1,6 kg")
        self.assertEqual(itens["ovos"].quantidade_formatada, "8 unid.")
        self.assertEqual(itens["sal"].quantidade_formatada, "q.b.")
        self.assertEqual(len(itens["farinha"].origens), 2)

        # Marcar e exportar texto
        lista.definir_marcado(itens["sal"].chave, True)
        texto = lista.exportar_texto()
        self.assertIn("Farinha — 1,6 kg", texto)
        self.assertIn("[x] Sal — q.b.", texto)

        with tempfile.TemporaryDirectory() as tmp:
            destino = Path(tmp) / "lista.txt"
            lista.guardar_ficheiro_txt(destino)
            self.assertTrue(destino.exists())
            self.assertIn("SABORFÁCIL", destino.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
