# AI-LOG.md — Diário de Interação com a Inteligência Artificial

> **Projeto:** SaborFácil — Aplicação de Receitas em Python  
> **Autor:** `[Bruno Almeida]`  
> **Ferramenta de IA utilizada:** Google Antigravity (modelo Gemini)  
> **Nota de transparência:** Este documento regista, de forma cronológica e honesta, todas as fases em que a IA foi utilizada no planeamento, implementação, testes e documentação deste trabalho.

---

## Fase 1 — Levantamento de Requisitos e Decisões de Arquitetura

- **Objetivo:** Definir todas as decisões técnicas e funcionais do projeto antes de escrever código, garantindo cumprimento do enunciado (Python, peso inferior a 19 MB, estruturas de dados claras, tratamento de erros e execução simples numa máquina limpa).
- **Resumo do prompt / interação:**
  - Partilhei os requisitos do enunciado (tema "Aplicação de receitas", critérios de avaliação, regras de integridade e checklist de entrega) e iniciei uma entrevista guiada (`/grill-me`) para decidir cada componente do projeto passo a passo.
- **O que a IA sugeriu:**
  - Apresentou alternativas comparadas (interface Tkinter vs. CLI vs. Flask; armazenamento JSON com CRUD vs. leitura fixa; arquitetura modular vs. ficheiro único; detalhes de pesquisa, conversão de unidades e agregação da lista de compras).
- **O que foi decidido / adaptado:**
  - Escolhi **Tkinter** por já vir incluído no Python (zero dependências externas, peso muito abaixo de 19 MB e forte impacto visual na demonstração).
  - Escolhi armazenamento em **JSON local** com **criação, edição e eliminação de receitas**, acompanhado de uma coleção inicial rica e variada em 4 categorias (expandida para **58 receitas**).
  - Optei por uma **estrutura modular** (`models.py`, `storage.py`, `logic.py`, `ui.py`, `main.py` e `tests/`) para separar claramente dados, lógica e interface gráfica.
  - Defini o nome **SaborFácil** e o tema visual claro em tons creme, terracota e verde-azeitona.
- **O que aprendi:**
  - Planeamento estruturado antes da codificação evita retrabalho e facilita explicar a arquitetura do projeto de forma lógica (separação de responsabilidades entre modelo, persistência, regras de negócio e interface).

---

## Fase 2 — Modelos de Dados, Persistência JSON e Lógica de Negócio

- **Objetivo:** Implementar as estruturas de dados, validação de entradas, persistência segura em ficheiro JSON e as regras centrais da aplicação (pesquisa, conversão de porções e lista de compras).
- **Resumo do prompt / interação:**
  - Após fechar todas as decisões da entrevista, solicitei a implementação dos módulos base (`models.py`, `storage.py`, `logic.py`) e do ficheiro inicial `data/receitas.json`.
- **O que a IA gerou:**
  - `models.py`: dataclasses `Ingrediente` e `Receita` com validação no `__post_init__` e métodos `to_dict()` / `from_dict()`.
  - `storage.py`: carregamento tolerante a registos individuais inválidos, escrita atómica (ficheiro `.tmp` seguido de `os.replace`) e geração automática de IDs únicos (`slug`).
  - `logic.py`: normalização de strings com `unicodedata` (para ignorar acentos), pesquisa por múltiplos ingredientes nos modos `"qualquer"` e `"todos"`, conversão proporcional de porções com ajuste automático `g ↔ kg` e `ml ↔ L`, e classe `ListaCompras` com agregação multi-receita e exportação `.txt`.
  - `data/receitas.json`: 18 receitas em português europeu com ingredientes partilhados entre receitas para evidenciar a pesquisa e a agregação.
- **Verificações e adaptações feitas:**
  - Foi garantida compatibilidade com versões Python 3.9+ usando `from __future__ import annotations`.
  - Foi assegurado que ingredientes marcados como `q.b.` não geram erros na conversão de porções nem na soma da lista de compras.
- **O que aprendi:**
  - Como utilizar `dataclasses` em Python para modelar entidades com validação automática no `__post_init__`.
  - Como `unicodedata.normalize("NFKD", ...)` permite fazer pesquisas insensíveis a acentos sem recorrer a bibliotecas externas.
  - A importância da escrita atómica (`os.replace`) para não corromper ficheiros JSON caso o programa feche durante uma gravação.

---

## Fase 3 — Interface Gráfica em Tkinter ("SaborFácil")

- **Objetivo:** Construir uma interface gráfica intuitiva, responsiva e resistente a entradas inválidas do utilizador.
- **Resumo do prompt / interação:**
  - Implementação de `ui.py` e `main.py` integrando todas as funções de `logic.py` e `storage.py`.
- **O que a IA gerou:**
  - Janela principal (`SaborFacilApp`) com dois separadores (`Receitas` e `Lista de Compras`), painel dividido redimensionável (`PanedWindow`), barra de pesquisa em tempo real, painel de detalhes com scroll suave, barra de conversão de porções (`−`, campo validado, `+`, `Aplicar`, `Repor`) e janela modal (`DialogoReceita`) para criar e editar receitas.
  - Tratamento de erros amigável através de caixas de diálogo (`messagebox`) sempre que o utilizador introduz dados inválidos (por exemplo, texto ou números negativos no número de porções).
- **Verificações e adaptações feitas:**
  - Na janela de criação/edição de receitas, o campo de quantidade é desativado automaticamente quando o utilizador escolhe a unidade `q.b.`, e aceita vírgula ou ponto como separador decimal.
- **O que aprendi:**
  - Como separar a lógica da interface gráfica: `ui.py` apenas recolhe eventos do utilizador e chama funções puras de `logic.py`, o que torna o código muito mais fácil de testar e manter.

---

## Fase 4 — Testes Unitários e Validação Funcional

- **Objetivo:** Confirmar automaticamente que todas as regras de negócio, validações e a própria interface gráfica funcionam sem erros.
- **Resumo do prompt / interação:**
  - Criação de uma suite de testes com `unittest` em `tests/test_saborfacil.py` e execução de um teste rápido (*smoke test*) de inicialização da interface Tkinter.
- **Resultados obtidos:**
  - **14 testes unitários executados e aprovados** (`Ran 14 tests in 0.014s — OK`), cobrindo:
    - Validação de `Ingrediente` e `Receita` (incluindo `q.b.` e entradas inválidas).
    - Carregamento sem avisos das 18 receitas de `data/receitas.json`, gravação/leitura e tolerância a ficheiros ausentes ou corrompidos.
    - Pesquisa multi-ingrediente sem acentos, conversão de porções (`600 g × 2 → 1,2 kg`) e agregação na `ListaCompras` (`600 g + 1 kg → 1,6 kg`) com exportação para `.txt`.
  - **Smoke test da UI (`UI_SMOKE_OK`):** confirmou o arranque do Tkinter, pesquisa, recálculo de porções e atualização da lista de compras sem erros.
- **O que aprendi:**
  - Como estruturar testes automatizados com `unittest` e `tempfile.TemporaryDirectory` para testar escrita em ficheiros sem alterar os dados reais da aplicação.

---

## Fase 4.1 — Expansão da Coleção de Receitas (+40 Receitas)

- **Objetivo:** Enriquecer a base de dados local para tornar a pesquisa por ingredientes e a lista de compras ainda mais completas na demonstração.
- **Resumo do prompt / interação:**
  - Pedi à IA para acrescentar mais 40 receitas ao ficheiro `data/receitas.json`.
- **O que a IA gerou / verificações feitas:**
  - Foram adicionadas 40 receitas (10 por categoria: *Entradas*, *Pratos Principais*, *Vegetariano* e *Sobremesas*), perfazendo um total de **58 receitas** com IDs únicos e unidades consistentes.
  - Os testes unitários foram atualizados e executados novamente para validar o carregamento sem erros nem avisos de todas as 58 receitas, mantendo o projeto muito abaixo de 19 MB.

---

## Fase 5 — Documentação e Preparação para Entrega

- **Objetivo:** Produzir documentação clara para reprodução numa máquina limpa e preparar o repositório GitHub e a demonstração de 10 minutos.
- **Resumo do prompt / interação:**
  - Geração do `README.md`, `AI-LOG.md` e `.gitignore` de acordo com os requisitos do enunciado, além da verificação do tamanho total do projeto (< 19 MB).
- **Verificações feitas:**
  - Confirmado que todos os requisitos do README estão incluídos (nome, descrição, tema, ferramenta de IA, passos de execução, funcionalidades e limitações conhecidas).
  - Confirmado que o projeto não inclui ambientes virtuais nem caches desnecessários e ocupa menos de 1 MB.

---

## Reflexão Final

O uso de IA neste projeto ajuda bastante a tornar ideias em projetos completos, com rapidez e com interfaces acessíveis e práticas.

Utilizar IA acelerou significativamente a criação da interface Tkinter e a escrita de testes abrangentes, permitindo focar a atenção na arquitetura do projeto, nos casos de erro e na validação prática de cada funcionalidade. A separação em módulos pequenos (`models.py`, `storage.py`, `logic.py`, `ui.py`) facilita compreender e explicar cada parte do código durante a demonstração.
