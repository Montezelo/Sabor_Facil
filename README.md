# SaborFácil — Aplicação de Receitas em Python

> **Autor:** `[Bruno Almeida]`  
> **Unidade Curricular:** `[UC00623 · Programar com sistemas de Inteligência Artificial]`  

---

## Descrição do Projeto

O **SaborFácil** é uma aplicação desktop leve desenvolvida em **Python** (usando apenas a biblioteca padrão, incluindo **Tkinter** para a interface gráfica) destinada à organização de uma coleção de receitas culinárias.

Permite consultar receitas pré-carregadas (e criar, editar ou apagar as suas próprias), pesquisar por um ou vários ingredientes, recalcular automaticamente as quantidades para qualquer número de porções e gerar uma lista de compras unificada pronta a exportar para `.txt`.

---

## Tema Escolhido

**Aplicação de receitas** — coleção de receitas com pesquisa por ingrediente, lista de compras gerada automaticamente e conversão de doses/porções.

---

## Ferramentas de IA Utilizadas

- **Google Antigravity** (assistente de desenvolvimento assistido por IA, com o modelo **Gemini**) — utilizada no apoio ao planeamento arquitetural (sessão interativa de levantamento de requisitos), geração assistida de código modular, criação do conjunto inicial de receitas em JSON, elaboração de testes unitários e revisão da documentação.

Todo o registo detalhado das interações, decisões técnicas e adaptações encontra-se documentado no ficheiro [`AI-LOG.md`](AI-LOG.md).

---

## Requisitos do Sistema

- **Python 3.9 ou superior** (com o módulo `tkinter`, incluído por defeito nas instalações oficiais do Python em Windows e macOS).
- **Nenhuma dependência externa (`pip install` não é necessário).**
- Espaço em disco inferior a **1 MB** (muito abaixo do limite máximo de 19 MB).

> **Nota para Linux (Ubuntu/Debian):** caso o `tkinter` não venha pré-instalado com o Python do sistema, instale-o com:
> ```bash
> sudo apt update && sudo apt install python3-tk
> ```

---

## Instruções de Instalação e Execução (Passo a Passo)

### 1. Obter o projeto

**Opção A — A partir do GitHub:**
```bash
git clone https://github.com/<teu-utilizador>/<nome-do-repositorio>.git
cd <nome-do-repositorio>
```

**Opção B — A partir do ficheiro ZIP submetido no Moodle:**
1. Extraia o ficheiro `.zip` para uma pasta no seu computador.
2. Abra um terminal (PowerShell, CMD ou Terminal) nessa pasta.

### 2. Verificar a instalação do Python

```bash
python --version
```
*(Em alguns sistemas macOS/Linux, utilize `python3` em vez de `python`.)*

### 3. Executar a aplicação

```bash
python main.py
```

A janela gráfica do **SaborFácil** abrirá automaticamente com as **18 receitas iniciais** prontas a utilizar.

### 4. Executar os testes unitários (opcional)

Para verificar todas as validações, regras de pesquisa, conversão de porções e agregação da lista de compras:

```bash
python -m unittest discover -s tests -v
```

---

## Estrutura do Projeto

```text
Receitas/
├── main.py                  # Ponto de entrada da aplicação
├── models.py                # Estruturas de dados (Ingrediente, Receita) e validação
├── storage.py               # Leitura/escrita atómica em JSON e geração de IDs únicos
├── logic.py                 # Pesquisa, conversão de porções/unidades e lista de compras
├── ui.py                    # Interface gráfica desktop em Tkinter (tema SaborFácil)
├── data/
│   └── receitas.json        # Coleção inicial de 18 receitas em 4 categorias
├── tests/
│   └── test_saborfacil.py   # 14 testes unitários (unittest)
├── README.md                # Documentação do projeto
├── AI-LOG.md                # Diário transparente de interação com a IA
└── .gitignore               # Ficheiros e pastas ignorados pelo Git
```

---

## Funcionalidades Implementadas

1. **Coleção de receitas pré-carregadas e gestão completa (CRUD):**
   - 18 receitas variadas organizadas em 4 categorias (*Entradas*, *Pratos Principais*, *Vegetariano* e *Sobremesas*).
   - Criar novas receitas, editar receitas existentes e apagar receitas (com diálogo de confirmação), guardando automaticamente em `data/receitas.json` através de escrita atómica.

2. **Pesquisa avançada por ingredientes, nome e categoria:**
   - Pesquisa por um ou vários ingredientes separados por vírgula (ex.: `ovos, cebola`).
   - Ignora acentos e diferenças entre maiúsculas/minúsculas (ex.: `acucar` encontra `Açúcar`).
   - Dois modos de pesquisa: **"Qualquer ingrediente"** (ordena por maior número de correspondências e exibe o rácio, ex.: `2/2 ingred.`) e **"Todos os ingredientes"**.
   - Filtros combináveis por nome da receita e categoria.

3. **Conversão automática de doses / porções e unidades:**
   - Ajuste rápido com botões `−` / `+`, entrada numérica direta (1 a 100 porções) e botão para repor as porções originais.
   - Conversão automática de unidades métricas para maior legibilidade (ex.: `1200 g → 1,2 kg`, `1500 ml → 1,5 L`, `0,5 kg → 500 g`).
   - Suporte nativo a ingredientes sem quantidade numérica (`q.b.`), mantidos inalterados na conversão.

4. **Lista de compras gerada automaticamente:**
   - Permite adicionar várias receitas, cada uma com o número de porções escolhido.
   - Agrega automaticamente ingredientes repetidos entre receitas, somando inclusive unidades métricas compatíveis (`g` + `kg`, `ml` + `L`).
   - Mostra de que receitas provém cada ingrediente.
   - Checkboxes interativas para marcar ingredientes que já tem em casa (riscados visualmente).
   - Exportação formatada da lista de compras para ficheiro `.txt`.

5. **Tratamento de erros e validação de entradas:**
   - Entradas inválidas (porções negativas, zero, texto não numérico, campos obrigatórios vazios, quantidades negativas) são validadas e apresentam mensagens claras ao utilizador sem encerrar a aplicação.
   - Se o ficheiro `receitas.json` não existir ou tiver algum registo individual corrompido, a aplicação recupera de forma segura e avisa o utilizador.

---

## Limitações Conhecidas

- **Unidades heterogéneas não são convertidas entre si:** se uma receita pedir `200 g` de farinha e outra pedir `2 chávenas` de farinha, surgem como linhas separadas na lista de compras porque a conversão entre volume caseiro e massa depende da densidade de cada ingrediente.
- **Correspondência exata de nome na agregação da lista de compras:** ingredientes com descrições distintas (por exemplo, `Tomate maduro` e `Tomate cherry`) são mantidos separados na lista de compras, o que é intencional para preservar a precisão do produto a comprar, mas não agrupa variações do mesmo alimento.
- **Armazenamento apenas local:** os dados são guardados localmente em `data/receitas.json` (sem sincronização na nuvem nem contas de utilizador).
- **Sem fotografias das receitas:** por decisão de design para manter o projeto leve (muito abaixo de 19 MB) e sem dependências de imagens externas, as receitas são apresentadas em formato textual organizado.
