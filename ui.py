"""Interface gráfica desktop da aplicação SaborFácil (Tkinter).

Implementa o tema claro acolhedor (creme, terracota e verde-azeitona),
layout dividido para pesquisa e detalhes de receitas, conversor de porções,
gestão de receitas (criar, editar e apagar) e separador de Lista de Compras
com agregação automática e exportação para ficheiro .txt.
"""

from __future__ import annotations

from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from typing import Callable

from logic import (
    ListaCompras,
    ResultadoPesquisa,
    converter_ingredientes_porcoes,
    formatar_quantidade,
    pesquisar_receitas,
    validar_porcoes,
)
from models import (
    CATEGORIAS,
    DIFICULDADES,
    Ingrediente,
    MAX_PORCOES,
    MIN_PORCOES,
    Receita,
    UNIDADES_PADRAO,
)
from storage import (
    CAMINHO_RECEITAS_PADRAO,
    ErroArmazenamento,
    carregar_receitas,
    gerar_id_unico,
    guardar_receitas,
)

# Paleta de cores "SaborFácil"
COR_FUNDO = "#FAF6F0"          # Creme suave
COR_CARTAO = "#FFFFFF"         # Branco quente
COR_BEGE = "#F2E9DC"           # Bege areia
COR_BORDA = "#E2D6C5"          # Borda suave
COR_TERRACOTA = "#C85A32"      # Acento principal
COR_TERRACOTA_ESC = "#A94825"  # Hover terracota
COR_OLIVA = "#4F6D45"          # Acento secundário (verde-azeitona)
COR_OLIVA_ESC = "#3E5636"      # Hover verde-azeitona
COR_TEXTO = "#2D2620"          # Castanho carvão
COR_TEXTO_SUAVE = "#6E6259"    # Texto secundário
COR_PERIGO = "#B83B3B"         # Apagar / aviso
COR_SELECAO = "#F6DFD3"        # Destaque suave

FONTE_TITULO = ("Segoe UI", 18, "bold")
FONTE_SUBTITULO = ("Segoe UI", 10)
FONTE_SECCAO = ("Segoe UI", 11, "bold")
FONTE_NORMAL = ("Segoe UI", 10)
FONTE_NORMAL_NEGRITO = ("Segoe UI", 10, "bold")
FONTE_PEQUENA = ("Segoe UI", 9)
FONTE_RISCADA = ("Segoe UI", 10, "overstrike")


class PainelRolavel(ttk.Frame):
    """Frame com barra de deslocação vertical suave para conteúdos extensos."""

    def __init__(self, parent: tk.Widget, bg: str = COR_CARTAO) -> None:
        super().__init__(parent)
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0)
        self.scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.conteudo = tk.Frame(self.canvas, bg=bg)

        self._janela_id = self.canvas.create_window((0, 0), window=self.conteudo, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)

        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")

        self.conteudo.bind("<Configure>", self._ajustar_regiao)
        self.canvas.bind("<Configure>", self._ajustar_largura)
        self.canvas.bind("<Enter>", self._ativar_scroll)
        self.canvas.bind("<Leave>", self._desativar_scroll)

    def _ajustar_regiao(self, _event: tk.Event[tk.Misc]) -> None:
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _ajustar_largura(self, event: tk.Event[tk.Misc]) -> None:
        self.canvas.itemconfigure(self._janela_id, width=event.width)

    def _ativar_scroll(self, _event: tk.Event[tk.Misc]) -> None:
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)

    def _desativar_scroll(self, _event: tk.Event[tk.Misc]) -> None:
        self.canvas.unbind_all("<MouseWheel>")

    def _on_mousewheel(self, event: tk.Event[tk.Misc]) -> None:
        if self.canvas.winfo_exists():
            self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def ir_para_topo(self) -> None:
        self.canvas.yview_moveto(0.0)


class DialogoReceita(tk.Toplevel):
    """Janela modal para criar uma nova receita ou editar uma existente."""

    def __init__(
        self,
        parent: tk.Tk,
        receitas_existentes: list[Receita],
        ao_guardar: Callable[[Receita, bool], None],
        receita_editar: Receita | None = None,
    ) -> None:
        super().__init__(parent)
        self.receitas_existentes = receitas_existentes
        self.ao_guardar = ao_guardar
        self.receita_editar = receita_editar
        self.ingredientes_temp: list[Ingrediente] = (
            list(receita_editar.ingredientes) if receita_editar else []
        )

        titulo = "Editar Receita" if receita_editar else "Nova Receita"
        self.title(f"{titulo} — SaborFácil")
        self.configure(bg=COR_FUNDO)
        self.geometry("680x700")
        self.minsize(600, 620)
        self.transient(parent)
        self.grab_set()

        self._construir_formulario()
        if receita_editar:
            self._preencher_dados(receita_editar)
        self._atualizar_lista_ingredientes()

    def _construir_formulario(self) -> None:
        container = tk.Frame(self, bg=COR_FUNDO, padx=18, pady=14)
        container.pack(fill="both", expand=True)

        cabecalho = tk.Label(
            container,
            text="Editar Receita" if self.receita_editar else "Criar Nova Receita",
            font=("Segoe UI", 14, "bold"),
            bg=COR_FUNDO,
            fg=COR_TEXTO,
        )
        cabecalho.pack(anchor="w", pady=(0, 10))

        # Bloco de dados principais
        frame_meta = tk.Frame(
            container,
            bg=COR_CARTAO,
            highlightbackground=COR_BORDA,
            highlightthickness=1,
            padx=12,
            pady=10,
        )
        frame_meta.pack(fill="x", pady=(0, 10))

        tk.Label(frame_meta, text="Nome da receita *", font=FONTE_PEQUENA, bg=COR_CARTAO, fg=COR_TEXTO_SUAVE).grid(
            row=0, column=0, columnspan=2, sticky="w"
        )
        self.var_nome = tk.StringVar()
        ttk.Entry(frame_meta, textvariable=self.var_nome, width=42).grid(
            row=1, column=0, columnspan=2, sticky="ew", padx=(0, 10), pady=(2, 8)
        )

        tk.Label(frame_meta, text="Categoria *", font=FONTE_PEQUENA, bg=COR_CARTAO, fg=COR_TEXTO_SUAVE).grid(
            row=0, column=2, sticky="w"
        )
        self.var_categoria = tk.StringVar(value=CATEGORIAS[1])
        ttk.Combobox(
            frame_meta,
            textvariable=self.var_categoria,
            values=CATEGORIAS,
            state="readonly",
            width=18,
        ).grid(row=1, column=2, sticky="ew", pady=(2, 8))

        tk.Label(frame_meta, text="Porções base *", font=FONTE_PEQUENA, bg=COR_CARTAO, fg=COR_TEXTO_SUAVE).grid(
            row=2, column=0, sticky="w"
        )
        self.var_porcoes = tk.StringVar(value="4")
        ttk.Entry(frame_meta, textvariable=self.var_porcoes, width=12).grid(
            row=3, column=0, sticky="w", pady=(2, 0)
        )

        tk.Label(frame_meta, text="Tempo (minutos) *", font=FONTE_PEQUENA, bg=COR_CARTAO, fg=COR_TEXTO_SUAVE).grid(
            row=2, column=1, sticky="w"
        )
        self.var_tempo = tk.StringVar(value="30")
        ttk.Entry(frame_meta, textvariable=self.var_tempo, width=12).grid(
            row=3, column=1, sticky="w", pady=(2, 0)
        )

        tk.Label(frame_meta, text="Dificuldade *", font=FONTE_PEQUENA, bg=COR_CARTAO, fg=COR_TEXTO_SUAVE).grid(
            row=2, column=2, sticky="w"
        )
        self.var_dificuldade = tk.StringVar(value=DIFICULDADES[0])
        ttk.Combobox(
            frame_meta,
            textvariable=self.var_dificuldade,
            values=DIFICULDADES,
            state="readonly",
            width=18,
        ).grid(row=3, column=2, sticky="ew", pady=(2, 0))

        frame_meta.columnconfigure(0, weight=1)
        frame_meta.columnconfigure(1, weight=1)
        frame_meta.columnconfigure(2, weight=1)

        # Bloco de ingredientes
        frame_ing = tk.Frame(
            container,
            bg=COR_CARTAO,
            highlightbackground=COR_BORDA,
            highlightthickness=1,
            padx=12,
            pady=10,
        )
        frame_ing.pack(fill="both", expand=True, pady=(0, 10))

        tk.Label(
            frame_ing,
            text="Ingredientes *",
            font=FONTE_NORMAL_NEGRITO,
            bg=COR_CARTAO,
            fg=COR_TEXTO,
        ).pack(anchor="w", pady=(0, 6))

        linha_add = tk.Frame(frame_ing, bg=COR_CARTAO)
        linha_add.pack(fill="x", pady=(0, 6))

        self.var_ing_nome = tk.StringVar()
        self.var_ing_qtd = tk.StringVar()
        self.var_ing_unid = tk.StringVar(value="g")

        tk.Label(linha_add, text="Ingrediente:", font=FONTE_PEQUENA, bg=COR_CARTAO, fg=COR_TEXTO_SUAVE).grid(row=0, column=0, sticky="w")
        ttk.Entry(linha_add, textvariable=self.var_ing_nome, width=26).grid(row=1, column=0, sticky="ew", padx=(0, 6))

        tk.Label(linha_add, text="Qtd.:", font=FONTE_PEQUENA, bg=COR_CARTAO, fg=COR_TEXTO_SUAVE).grid(row=0, column=1, sticky="w")
        self.entry_ing_qtd = ttk.Entry(linha_add, textvariable=self.var_ing_qtd, width=9)
        self.entry_ing_qtd.grid(row=1, column=1, padx=(0, 6))

        tk.Label(linha_add, text="Unidade:", font=FONTE_PEQUENA, bg=COR_CARTAO, fg=COR_TEXTO_SUAVE).grid(row=0, column=2, sticky="w")
        combo_unid = ttk.Combobox(
            linha_add,
            textvariable=self.var_ing_unid,
            values=UNIDADES_PADRAO,
            state="readonly",
            width=10,
        )
        combo_unid.grid(row=1, column=2, padx=(0, 6))
        combo_unid.bind("<<ComboboxSelected>>", self._ao_mudar_unidade)

        tk.Button(
            linha_add,
            text="+ Adicionar",
            command=self._adicionar_ingrediente,
            bg=COR_OLIVA,
            fg="white",
            activebackground=COR_OLIVA_ESC,
            activeforeground="white",
            relief="flat",
            padx=10,
            pady=4,
            cursor="hand2",
            font=FONTE_PEQUENA,
        ).grid(row=1, column=3, sticky="e")

        linha_add.columnconfigure(0, weight=1)

        lista_frame = tk.Frame(frame_ing, bg=COR_CARTAO)
        lista_frame.pack(fill="both", expand=True)

        self.tree_ing = ttk.Treeview(
            lista_frame,
            columns=("nome", "qtd"),
            show="headings",
            height=5,
            selectmode="browse",
        )
        self.tree_ing.heading("nome", text="Ingrediente")
        self.tree_ing.heading("qtd", text="Quantidade")
        self.tree_ing.column("nome", width=360, anchor="w")
        self.tree_ing.column("qtd", width=120, anchor="e")

        scroll_ing = ttk.Scrollbar(lista_frame, orient="vertical", command=self.tree_ing.yview)
        self.tree_ing.configure(yscrollcommand=scroll_ing.set)
        self.tree_ing.pack(side="left", fill="both", expand=True)
        scroll_ing.pack(side="right", fill="y")

        rodape_ing = tk.Frame(frame_ing, bg=COR_CARTAO)
        rodape_ing.pack(fill="x", pady=(6, 0))
        tk.Label(
            rodape_ing,
            text="Dica: use unidade 'q.b.' para sal, pimenta ou temperos a gosto.",
            font=FONTE_PEQUENA,
            bg=COR_CARTAO,
            fg=COR_TEXTO_SUAVE,
        ).pack(side="left")
        tk.Button(
            rodape_ing,
            text="Remover selecionado",
            command=self._remover_ingrediente,
            bg=COR_BEGE,
            fg=COR_TEXTO,
            relief="flat",
            padx=8,
            pady=3,
            cursor="hand2",
            font=FONTE_PEQUENA,
        ).pack(side="right")

        # Passos e notas
        frame_passos = tk.Frame(
            container,
            bg=COR_CARTAO,
            highlightbackground=COR_BORDA,
            highlightthickness=1,
            padx=12,
            pady=10,
        )
        frame_passos.pack(fill="both", expand=True, pady=(0, 10))

        tk.Label(
            frame_passos,
            text="Modo de preparação * (escreva um passo por linha)",
            font=FONTE_NORMAL_NEGRITO,
            bg=COR_CARTAO,
            fg=COR_TEXTO,
        ).pack(anchor="w", pady=(0, 4))

        self.txt_passos = tk.Text(
            frame_passos,
            height=5,
            font=FONTE_NORMAL,
            wrap="word",
            relief="solid",
            bd=1,
            highlightthickness=0,
        )
        self.txt_passos.pack(fill="both", expand=True, pady=(0, 8))

        tk.Label(
            frame_passos,
            text="Notas / dicas (opcional)",
            font=FONTE_PEQUENA,
            bg=COR_CARTAO,
            fg=COR_TEXTO_SUAVE,
        ).pack(anchor="w")
        self.var_notas = tk.StringVar()
        ttk.Entry(frame_passos, textvariable=self.var_notas).pack(fill="x", pady=(2, 0))

        # Botões finais
        botoes = tk.Frame(container, bg=COR_FUNDO)
        botoes.pack(fill="x")

        tk.Button(
            botoes,
            text="Cancelar",
            command=self.destroy,
            bg=COR_BEGE,
            fg=COR_TEXTO,
            relief="flat",
            padx=14,
            pady=6,
            cursor="hand2",
            font=FONTE_NORMAL,
        ).pack(side="right", padx=(8, 0))

        tk.Button(
            botoes,
            text="Guardar Receita",
            command=self._guardar,
            bg=COR_TERRACOTA,
            fg="white",
            activebackground=COR_TERRACOTA_ESC,
            activeforeground="white",
            relief="flat",
            padx=16,
            pady=6,
            cursor="hand2",
            font=FONTE_NORMAL_NEGRITO,
        ).pack(side="right")

    def _preencher_dados(self, receita: Receita) -> None:
        self.var_nome.set(receita.nome)
        self.var_categoria.set(receita.categoria)
        self.var_porcoes.set(str(receita.porcoes))
        self.var_tempo.set(str(receita.tempo_minutos))
        self.var_dificuldade.set(receita.dificuldade)
        self.txt_passos.insert("1.0", "\n".join(receita.passos))
        self.var_notas.set(receita.notas)

    def _ao_mudar_unidade(self, _event: tk.Event[tk.Misc]) -> None:
        if self.var_ing_unid.get() == "q.b.":
            self.var_ing_qtd.set("")
            self.entry_ing_qtd.configure(state="disabled")
        else:
            self.entry_ing_qtd.configure(state="normal")

    def _adicionar_ingrediente(self) -> None:
        nome = self.var_ing_nome.get().strip()
        unidade = self.var_ing_unid.get().strip()
        qtd_texto = self.var_ing_qtd.get().strip().replace(",", ".")

        quantidade: float | None = None
        if unidade != "q.b.":
            try:
                quantidade = float(qtd_texto)
            except ValueError:
                messagebox.showwarning(
                    "Quantidade inválida",
                    "Indique uma quantidade numérica positiva (ex.: 200 ou 1,5) ou escolha a unidade 'q.b.'.",
                    parent=self,
                )
                return

        try:
            ingrediente = Ingrediente(nome=nome, quantidade=quantidade, unidade=unidade)
        except ValueError as exc:
            messagebox.showwarning("Ingrediente inválido", str(exc), parent=self)
            return

        self.ingredientes_temp.append(ingrediente)
        self.var_ing_nome.set("")
        self.var_ing_qtd.set("")
        self._atualizar_lista_ingredientes()

    def _remover_ingrediente(self) -> None:
        selecao = self.tree_ing.selection()
        if not selecao:
            messagebox.showinfo(
                "Nenhum ingrediente selecionado",
                "Selecione primeiro o ingrediente que pretende remover.",
                parent=self,
            )
            return
        indice = int(selecao[0])
        self.ingredientes_temp.pop(indice)
        self._atualizar_lista_ingredientes()

    def _atualizar_lista_ingredientes(self) -> None:
        for item in self.tree_ing.get_children():
            self.tree_ing.delete(item)
        for indice, ing in enumerate(self.ingredientes_temp):
            self.tree_ing.insert(
                "",
                "end",
                iid=str(indice),
                values=(ing.nome, formatar_quantidade(ing.quantidade, ing.unidade)),
            )

    def _guardar(self) -> None:
        passos_brutos = self.txt_passos.get("1.0", "end").splitlines()
        passos = [linha.strip() for linha in passos_brutos if linha.strip()]

        try:
            porcoes = validar_porcoes(self.var_porcoes.get())
        except ValueError as exc:
            messagebox.showwarning("Porções inválidas", str(exc), parent=self)
            return

        try:
            tempo_texto = self.var_tempo.get().strip()
            if not tempo_texto.isdigit():
                raise ValueError("O tempo de preparação deve ser um número inteiro de minutos.")
            tempo = int(tempo_texto)
        except ValueError as exc:
            messagebox.showwarning("Tempo inválido", str(exc), parent=self)
            return

        receita_id = (
            self.receita_editar.id
            if self.receita_editar
            else gerar_id_unico(self.var_nome.get(), self.receitas_existentes)
        )

        try:
            nova_receita = Receita(
                id=receita_id,
                nome=self.var_nome.get(),
                categoria=self.var_categoria.get(),
                porcoes=porcoes,
                tempo_minutos=tempo,
                dificuldade=self.var_dificuldade.get(),
                ingredientes=list(self.ingredientes_temp),
                passos=passos,
                notas=self.var_notas.get(),
            )
        except ValueError as exc:
            messagebox.showwarning("Dados incompletos ou inválidos", str(exc), parent=self)
            return

        self.ao_guardar(nova_receita, self.receita_editar is not None)
        self.destroy()


class SaborFacilApp(tk.Tk):
    """Janela principal da aplicação SaborFácil."""

    def __init__(self, caminho_dados: Path = CAMINHO_RECEITAS_PADRAO) -> None:
        super().__init__()
        self.caminho_dados = Path(caminho_dados)
        self.receitas: list[Receita] = []
        self.resultados_atuais: list[ResultadoPesquisa] = []
        self.receita_selecionada: Receita | None = None
        self.porcoes_atuais: int = 4
        self.lista_compras = ListaCompras()

        self.title("SaborFácil — Coleção de Receitas e Lista de Compras")
        self.geometry("1120x740")
        self.minsize(920, 620)
        self.configure(bg=COR_FUNDO)

        self._configurar_estilos()
        self._construir_interface()
        self._carregar_dados_iniciais()

    def _configurar_estilos(self) -> None:
        estilo = ttk.Style(self)
        temas_disponiveis = estilo.theme_names()
        if "clam" in temas_disponiveis:
            estilo.theme_use("clam")

        estilo.configure("TFrame", background=COR_FUNDO)
        estilo.configure("TNotebook", background=COR_FUNDO, borderwidth=0)
        estilo.configure(
            "TNotebook.Tab",
            background=COR_BEGE,
            foreground=COR_TEXTO,
            padding=(16, 8),
            font=FONTE_NORMAL_NEGRITO,
        )
        estilo.map(
            "TNotebook.Tab",
            background=[("selected", COR_CARTAO)],
            foreground=[("selected", COR_TERRACOTA)],
        )
        estilo.configure(
            "Treeview",
            background=COR_CARTAO,
            fieldbackground=COR_CARTAO,
            foreground=COR_TEXTO,
            rowheight=28,
            font=FONTE_NORMAL,
            borderwidth=0,
        )
        estilo.configure(
            "Treeview.Heading",
            background=COR_BEGE,
            foreground=COR_TEXTO,
            font=FONTE_PEQUENA,
            relief="flat",
        )
        estilo.map(
            "Treeview",
            background=[("selected", COR_SELECAO)],
            foreground=[("selected", COR_TEXTO)],
        )
        estilo.configure(
            "TRadiobutton",
            background=COR_CARTAO,
            foreground=COR_TEXTO,
            font=FONTE_PEQUENA,
        )
        estilo.configure("TCombobox", fieldbackground="white", font=FONTE_NORMAL)

    def _construir_interface(self) -> None:
        # Barra superior
        barra_topo = tk.Frame(
            self,
            bg=COR_BEGE,
            highlightbackground=COR_BORDA,
            highlightthickness=1,
            padx=20,
            pady=12,
        )
        barra_topo.pack(fill="x")

        bloco_titulo = tk.Frame(barra_topo, bg=COR_BEGE)
        bloco_titulo.pack(side="left")

        tk.Label(
            bloco_titulo,
            text="SaborFácil",
            font=FONTE_TITULO,
            bg=COR_BEGE,
            fg=COR_TERRACOTA,
        ).pack(anchor="w")
        tk.Label(
            bloco_titulo,
            text="Pesquisa por ingredientes, conversão de porções e lista de compras automática",
            font=FONTE_SUBTITULO,
            bg=COR_BEGE,
            fg=COR_TEXTO_SUAVE,
        ).pack(anchor="w")

        acoes_topo = tk.Frame(barra_topo, bg=COR_BEGE)
        acoes_topo.pack(side="right")

        self.lbl_badge_compras = tk.Label(
            acoes_topo,
            text="Lista de Compras: 0 receitas",
            font=FONTE_PEQUENA,
            bg=COR_CARTAO,
            fg=COR_OLIVA,
            padx=10,
            pady=6,
            highlightbackground=COR_BORDA,
            highlightthickness=1,
            cursor="hand2",
        )
        self.lbl_badge_compras.pack(side="left", padx=(0, 10))
        self.lbl_badge_compras.bind(
            "<Button-1>", lambda _e: self.notebook.select(self.aba_compras)
        )

        tk.Button(
            acoes_topo,
            text="+ Nova Receita",
            command=self._abrir_nova_receita,
            bg=COR_TERRACOTA,
            fg="white",
            activebackground=COR_TERRACOTA_ESC,
            activeforeground="white",
            relief="flat",
            padx=14,
            pady=7,
            cursor="hand2",
            font=FONTE_NORMAL_NEGRITO,
        ).pack(side="left")

        # Separadores principais
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=14, pady=12)

        self.aba_receitas = tk.Frame(self.notebook, bg=COR_FUNDO)
        self.aba_compras = tk.Frame(self.notebook, bg=COR_FUNDO)

        self.notebook.add(self.aba_receitas, text="  Receitas  ")
        self.notebook.add(self.aba_compras, text="  Lista de Compras (0)  ")

        self._construir_aba_receitas()
        self._construir_aba_compras()

    def _construir_aba_receitas(self) -> None:
        divisor = tk.PanedWindow(
            self.aba_receitas,
            orient="horizontal",
            bg=COR_FUNDO,
            sashwidth=8,
            sashrelief="flat",
        )
        divisor.pack(fill="both", expand=True, pady=(8, 0))

        # Painel esquerdo: pesquisa e lista de receitas
        painel_esq = tk.Frame(divisor, bg=COR_FUNDO)
        divisor.add(painel_esq, minsize=340, width=410)

        cartao_pesquisa = tk.Frame(
            painel_esq,
            bg=COR_CARTAO,
            highlightbackground=COR_BORDA,
            highlightthickness=1,
            padx=12,
            pady=10,
        )
        cartao_pesquisa.pack(fill="x", pady=(0, 10))

        tk.Label(
            cartao_pesquisa,
            text="Pesquisar e Filtrar",
            font=FONTE_SECCAO,
            bg=COR_CARTAO,
            fg=COR_TEXTO,
        ).pack(anchor="w", pady=(0, 6))

        tk.Label(
            cartao_pesquisa,
            text="Nome da receita:",
            font=FONTE_PEQUENA,
            bg=COR_CARTAO,
            fg=COR_TEXTO_SUAVE,
        ).pack(anchor="w")
        self.var_busca_nome = tk.StringVar()
        entry_nome = ttk.Entry(cartao_pesquisa, textvariable=self.var_busca_nome)
        entry_nome.pack(fill="x", pady=(2, 6))
        entry_nome.bind("<KeyRelease>", lambda _e: self._aplicar_pesquisa())

        tk.Label(
            cartao_pesquisa,
            text="Ingredientes (separados por vírgula — ex.: ovos, cebola):",
            font=FONTE_PEQUENA,
            bg=COR_CARTAO,
            fg=COR_TEXTO_SUAVE,
        ).pack(anchor="w")
        self.var_busca_ing = tk.StringVar()
        entry_ing = ttk.Entry(cartao_pesquisa, textvariable=self.var_busca_ing)
        entry_ing.pack(fill="x", pady=(2, 6))
        entry_ing.bind("<KeyRelease>", lambda _e: self._aplicar_pesquisa())

        linha_modo = tk.Frame(cartao_pesquisa, bg=COR_CARTAO)
        linha_modo.pack(fill="x", pady=(0, 6))
        self.var_modo_busca = tk.StringVar(value="qualquer")
        ttk.Radiobutton(
            linha_modo,
            text="Qualquer ingrediente",
            value="qualquer",
            variable=self.var_modo_busca,
            command=self._aplicar_pesquisa,
        ).pack(side="left", padx=(0, 10))
        ttk.Radiobutton(
            linha_modo,
            text="Todos os ingredientes",
            value="todos",
            variable=self.var_modo_busca,
            command=self._aplicar_pesquisa,
        ).pack(side="left")

        linha_cat = tk.Frame(cartao_pesquisa, bg=COR_CARTAO)
        linha_cat.pack(fill="x")
        tk.Label(
            linha_cat,
            text="Categoria:",
            font=FONTE_PEQUENA,
            bg=COR_CARTAO,
            fg=COR_TEXTO_SUAVE,
        ).pack(side="left", padx=(0, 6))

        self.var_filtro_cat = tk.StringVar(value="Todas")
        combo_cat = ttk.Combobox(
            linha_cat,
            textvariable=self.var_filtro_cat,
            values=("Todas",) + CATEGORIAS,
            state="readonly",
            width=18,
        )
        combo_cat.pack(side="left", fill="x", expand=True, padx=(0, 8))
        combo_cat.bind("<<ComboboxSelected>>", lambda _e: self._aplicar_pesquisa())

        tk.Button(
            linha_cat,
            text="Limpar",
            command=self._limpar_filtros,
            bg=COR_BEGE,
            fg=COR_TEXTO,
            relief="flat",
            padx=10,
            pady=4,
            cursor="hand2",
            font=FONTE_PEQUENA,
        ).pack(side="right")

        # Lista de receitas
        cartao_lista = tk.Frame(
            painel_esq,
            bg=COR_CARTAO,
            highlightbackground=COR_BORDA,
            highlightthickness=1,
            padx=8,
            pady=8,
        )
        cartao_lista.pack(fill="both", expand=True)

        self.lbl_contagem = tk.Label(
            cartao_lista,
            text="A mostrar 0 receitas",
            font=FONTE_PEQUENA,
            bg=COR_CARTAO,
            fg=COR_TEXTO_SUAVE,
        )
        self.lbl_contagem.pack(anchor="w", padx=4, pady=(0, 6))

        frame_tree = tk.Frame(cartao_lista, bg=COR_CARTAO)
        frame_tree.pack(fill="both", expand=True)

        self.tree_receitas = ttk.Treeview(
            frame_tree,
            columns=("nome", "categoria", "info"),
            show="headings",
            selectmode="browse",
        )
        self.tree_receitas.heading("nome", text="Receita")
        self.tree_receitas.heading("categoria", text="Categoria")
        self.tree_receitas.heading("info", text="Tempo / Match")
        self.tree_receitas.column("nome", width=195, anchor="w")
        self.tree_receitas.column("categoria", width=105, anchor="w")
        self.tree_receitas.column("info", width=80, anchor="center")

        scroll_lista = ttk.Scrollbar(
            frame_tree, orient="vertical", command=self.tree_receitas.yview
        )
        self.tree_receitas.configure(yscrollcommand=scroll_lista.set)
        self.tree_receitas.pack(side="left", fill="both", expand=True)
        scroll_lista.pack(side="right", fill="y")
        self.tree_receitas.bind("<<TreeviewSelect>>", self._ao_selecionar_receita)

        # Painel direito: detalhes da receita selecionada
        painel_dir = tk.Frame(
            divisor,
            bg=COR_CARTAO,
            highlightbackground=COR_BORDA,
            highlightthickness=1,
        )
        divisor.add(painel_dir, minsize=460)

        self.painel_detalhe = PainelRolavel(painel_dir, bg=COR_CARTAO)
        self.painel_detalhe.pack(fill="both", expand=True)
        self._mostrar_estado_vazio_detalhe()

    def _construir_aba_compras(self) -> None:
        container = tk.Frame(self.aba_compras, bg=COR_FUNDO, pady=8)
        container.pack(fill="both", expand=True)

        # Secção superior: receitas adicionadas
        cartao_receitas = tk.Frame(
            container,
            bg=COR_CARTAO,
            highlightbackground=COR_BORDA,
            highlightthickness=1,
            padx=14,
            pady=10,
        )
        cartao_receitas.pack(fill="x", pady=(0, 10))

        tk.Label(
            cartao_receitas,
            text="Receitas incluídas na Lista de Compras",
            font=FONTE_SECCAO,
            bg=COR_CARTAO,
            fg=COR_TEXTO,
        ).pack(anchor="w", pady=(0, 6))

        self.frame_receitas_compras = tk.Frame(cartao_receitas, bg=COR_CARTAO)
        self.frame_receitas_compras.pack(fill="x")

        # Secção principal: ingredientes agregados com checkboxes
        cartao_itens = tk.Frame(
            container,
            bg=COR_CARTAO,
            highlightbackground=COR_BORDA,
            highlightthickness=1,
            padx=14,
            pady=10,
        )
        cartao_itens.pack(fill="both", expand=True, pady=(0, 10))

        topo_itens = tk.Frame(cartao_itens, bg=COR_CARTAO)
        topo_itens.pack(fill="x", pady=(0, 8))

        tk.Label(
            topo_itens,
            text="Ingredientes Agregados Automaticamente",
            font=FONTE_SECCAO,
            bg=COR_CARTAO,
            fg=COR_TEXTO,
        ).pack(side="left")

        tk.Label(
            topo_itens,
            text="Marque os ingredientes que já tem em casa",
            font=FONTE_PEQUENA,
            bg=COR_CARTAO,
            fg=COR_TEXTO_SUAVE,
        ).pack(side="right")

        self.painel_itens_compras = PainelRolavel(cartao_itens, bg=COR_CARTAO)
        self.painel_itens_compras.pack(fill="both", expand=True)

        # Barra de ações inferior
        barra_acoes = tk.Frame(
            container,
            bg=COR_BEGE,
            highlightbackground=COR_BORDA,
            highlightthickness=1,
            padx=14,
            pady=10,
        )
        barra_acoes.pack(fill="x")

        self.lbl_resumo_compras = tk.Label(
            barra_acoes,
            text="Nenhum ingrediente na lista.",
            font=FONTE_NORMAL_NEGRITO,
            bg=COR_BEGE,
            fg=COR_TEXTO,
        )
        self.lbl_resumo_compras.pack(side="left")

        tk.Button(
            barra_acoes,
            text="Exportar para .txt",
            command=self._exportar_lista_compras,
            bg=COR_OLIVA,
            fg="white",
            activebackground=COR_OLIVA_ESC,
            activeforeground="white",
            relief="flat",
            padx=14,
            pady=6,
            cursor="hand2",
            font=FONTE_NORMAL_NEGRITO,
        ).pack(side="right", padx=(8, 0))

        tk.Button(
            barra_acoes,
            text="Desmarcar todos",
            command=self._desmarcar_todos_compras,
            bg=COR_CARTAO,
            fg=COR_TEXTO,
            relief="flat",
            padx=12,
            pady=6,
            cursor="hand2",
            font=FONTE_NORMAL,
        ).pack(side="right", padx=(8, 0))

        tk.Button(
            barra_acoes,
            text="Limpar lista",
            command=self._limpar_lista_compras,
            bg=COR_PERIGO,
            fg="white",
            relief="flat",
            padx=12,
            pady=6,
            cursor="hand2",
            font=FONTE_NORMAL,
        ).pack(side="right")

        self._atualizar_aba_compras()

    # ------------------------------------------------------------------
    # Gestão de dados e pesquisa
    # ------------------------------------------------------------------

    def _carregar_dados_iniciais(self) -> None:
        try:
            self.receitas, avisos = carregar_receitas(self.caminho_dados)
        except ErroArmazenamento as exc:
            messagebox.showerror(
                "Erro ao carregar receitas",
                f"{exc}\n\nA aplicação será iniciada com a lista vazia.",
                parent=self,
            )
            self.receitas = []
            avisos = []

        if avisos:
            messagebox.showwarning(
                "Aviso ao carregar receitas",
                "\n".join(avisos[:5]),
                parent=self,
            )

        self._aplicar_pesquisa()
        if self.resultados_atuais:
            primeiro_id = self.resultados_atuais[0].receita.id
            self.tree_receitas.selection_set(primeiro_id)
            self.tree_receitas.focus(primeiro_id)
            self._selecionar_receita_por_id(primeiro_id)

    def _persistir_receitas(self) -> bool:
        try:
            guardar_receitas(self.receitas, self.caminho_dados)
            return True
        except ErroArmazenamento as exc:
            messagebox.showerror("Erro ao guardar", str(exc), parent=self)
            return False

    def _aplicar_pesquisa(self) -> None:
        id_anterior = self.receita_selecionada.id if self.receita_selecionada else None

        self.resultados_atuais = pesquisar_receitas(
            self.receitas,
            termo_nome=self.var_busca_nome.get(),
            termos_ingredientes=self.var_busca_ing.get(),
            modo=self.var_modo_busca.get(),
            categoria=self.var_filtro_cat.get(),
        )

        for item in self.tree_receitas.get_children():
            self.tree_receitas.delete(item)

        for res in self.resultados_atuais:
            info = (
                res.etiqueta_compatibilidade
                if res.total_termos > 0
                else f"{res.receita.tempo_minutos} min"
            )
            self.tree_receitas.insert(
                "",
                "end",
                iid=res.receita.id,
                values=(res.receita.nome, res.receita.categoria, info),
            )

        total = len(self.receitas)
        mostradas = len(self.resultados_atuais)
        self.lbl_contagem.configure(text=f"A mostrar {mostradas} de {total} receitas")

        if id_anterior and self.tree_receitas.exists(id_anterior):
            self.tree_receitas.selection_set(id_anterior)
        elif not self.resultados_atuais:
            self.receita_selecionada = None
            self._mostrar_estado_vazio_detalhe(
                "Nenhuma receita corresponde aos filtros aplicados."
            )

    def _limpar_filtros(self) -> None:
        self.var_busca_nome.set("")
        self.var_busca_ing.set("")
        self.var_modo_busca.set("qualquer")
        self.var_filtro_cat.set("Todas")
        self._aplicar_pesquisa()

    def _ao_selecionar_receita(self, _event: tk.Event[tk.Misc]) -> None:
        selecao = self.tree_receitas.selection()
        if selecao:
            self._selecionar_receita_por_id(selecao[0])

    def _selecionar_receita_por_id(self, receita_id: str) -> None:
        for receita in self.receitas:
            if receita.id == receita_id:
                self.receita_selecionada = receita
                self.porcoes_atuais = receita.porcoes
                self._renderizar_detalhe_receita()
                return

    # ------------------------------------------------------------------
    # Painel de detalhe e conversão de porções
    # ------------------------------------------------------------------

    def _mostrar_estado_vazio_detalhe(
        self, mensagem: str = "Selecione uma receita à esquerda para ver os detalhes."
    ) -> None:
        for widget in self.painel_detalhe.conteudo.winfo_children():
            widget.destroy()

        tk.Label(
            self.painel_detalhe.conteudo,
            text=mensagem,
            font=("Segoe UI", 11),
            bg=COR_CARTAO,
            fg=COR_TEXTO_SUAVE,
            pady=60,
        ).pack(expand=True)

    def _renderizar_detalhe_receita(self) -> None:
        receita = self.receita_selecionada
        if not receita:
            self._mostrar_estado_vazio_detalhe()
            return

        for widget in self.painel_detalhe.conteudo.winfo_children():
            widget.destroy()

        corpo = tk.Frame(self.painel_detalhe.conteudo, bg=COR_CARTAO, padx=22, pady=18)
        corpo.pack(fill="both", expand=True)

        # Cabeçalho da receita
        topo = tk.Frame(corpo, bg=COR_CARTAO)
        topo.pack(fill="x", pady=(0, 10))

        esq_topo = tk.Frame(topo, bg=COR_CARTAO)
        esq_topo.pack(side="left", fill="x", expand=True)

        tk.Label(
            esq_topo,
            text=receita.nome,
            font=("Segoe UI", 16, "bold"),
            bg=COR_CARTAO,
            fg=COR_TEXTO,
            wraplength=420,
            justify="left",
        ).pack(anchor="w")

        meta_texto = (
            f"{receita.categoria}  •  {receita.tempo_minutos} min  •  "
            f"Dificuldade: {receita.dificuldade}  •  Base: {receita.porcoes} porções"
        )
        tk.Label(
            esq_topo,
            text=meta_texto,
            font=FONTE_PEQUENA,
            bg=COR_CARTAO,
            fg=COR_TEXTO_SUAVE,
        ).pack(anchor="w", pady=(4, 0))

        acoes_receita = tk.Frame(topo, bg=COR_CARTAO)
        acoes_receita.pack(side="right", anchor="n")

        tk.Button(
            acoes_receita,
            text="Editar",
            command=self._abrir_editar_receita,
            bg=COR_BEGE,
            fg=COR_TEXTO,
            relief="flat",
            padx=10,
            pady=5,
            cursor="hand2",
            font=FONTE_PEQUENA,
        ).pack(side="left", padx=(0, 6))

        tk.Button(
            acoes_receita,
            text="Apagar",
            command=self._apagar_receita_atual,
            bg="#F8E2E2",
            fg=COR_PERIGO,
            relief="flat",
            padx=10,
            pady=5,
            cursor="hand2",
            font=FONTE_PEQUENA,
        ).pack(side="left")

        # Cartão de conversão de porções + adicionar à lista de compras
        barra_porcoes = tk.Frame(
            corpo,
            bg=COR_FUNDO,
            highlightbackground=COR_BORDA,
            highlightthickness=1,
            padx=12,
            pady=10,
        )
        barra_porcoes.pack(fill="x", pady=(4, 16))

        tk.Label(
            barra_porcoes,
            text="Porções:",
            font=FONTE_NORMAL_NEGRITO,
            bg=COR_FUNDO,
            fg=COR_TEXTO,
        ).pack(side="left", padx=(0, 8))

        tk.Button(
            barra_porcoes,
            text="−",
            command=lambda: self._ajustar_porcoes_delta(-1),
            bg=COR_BEGE,
            fg=COR_TEXTO,
            relief="flat",
            width=3,
            cursor="hand2",
            font=FONTE_NORMAL_NEGRITO,
        ).pack(side="left")

        self.var_porcoes_detalhe = tk.StringVar(value=str(self.porcoes_atuais))
        entry_porcoes = ttk.Entry(
            barra_porcoes,
            textvariable=self.var_porcoes_detalhe,
            width=5,
            justify="center",
        )
        entry_porcoes.pack(side="left", padx=4)
        entry_porcoes.bind("<Return>", lambda _e: self._aplicar_porcoes_digitadas())

        tk.Button(
            barra_porcoes,
            text="+",
            command=lambda: self._ajustar_porcoes_delta(1),
            bg=COR_BEGE,
            fg=COR_TEXTO,
            relief="flat",
            width=3,
            cursor="hand2",
            font=FONTE_NORMAL_NEGRITO,
        ).pack(side="left")

        tk.Button(
            barra_porcoes,
            text="Aplicar",
            command=self._aplicar_porcoes_digitadas,
            bg=COR_TERRACOTA,
            fg="white",
            activebackground=COR_TERRACOTA_ESC,
            activeforeground="white",
            relief="flat",
            padx=10,
            pady=4,
            cursor="hand2",
            font=FONTE_PEQUENA,
        ).pack(side="left", padx=(8, 4))

        tk.Button(
            barra_porcoes,
            text=f"Repor ({receita.porcoes})",
            command=lambda: self._definir_porcoes(receita.porcoes),
            bg=COR_CARTAO,
            fg=COR_TEXTO_SUAVE,
            relief="flat",
            padx=8,
            pady=4,
            cursor="hand2",
            font=FONTE_PEQUENA,
        ).pack(side="left")

        tk.Button(
            barra_porcoes,
            text="+ Lista de Compras",
            command=self._adicionar_atual_lista_compras,
            bg=COR_OLIVA,
            fg="white",
            activebackground=COR_OLIVA_ESC,
            activeforeground="white",
            relief="flat",
            padx=12,
            pady=5,
            cursor="hand2",
            font=FONTE_NORMAL_NEGRITO,
        ).pack(side="right")

        # Secção Ingredientes convertidos
        sufixo = "porção" if self.porcoes_atuais == 1 else "porções"
        tk.Label(
            corpo,
            text=f"Ingredientes (para {self.porcoes_atuais} {sufixo})",
            font=FONTE_SECCAO,
            bg=COR_CARTAO,
            fg=COR_TERRACOTA,
        ).pack(anchor="w", pady=(0, 8))

        ingredientes_convertidos = converter_ingredientes_porcoes(
            receita, self.porcoes_atuais
        )
        bloco_ing = tk.Frame(corpo, bg=COR_CARTAO)
        bloco_ing.pack(fill="x", pady=(0, 16))

        for ing in ingredientes_convertidos:
            linha = tk.Frame(bloco_ing, bg=COR_CARTAO, pady=3)
            linha.pack(fill="x")
            tk.Label(
                linha,
                text=f"•  {ing.nome}",
                font=FONTE_NORMAL,
                bg=COR_CARTAO,
                fg=COR_TEXTO,
            ).pack(side="left")
            tk.Label(
                linha,
                text=formatar_quantidade(ing.quantidade, ing.unidade),
                font=FONTE_NORMAL_NEGRITO,
                bg=COR_CARTAO,
                fg=COR_OLIVA,
            ).pack(side="right")
            tk.Frame(bloco_ing, bg="#F1EAE0", height=1).pack(fill="x")

        # Secção Modo de preparação
        tk.Label(
            corpo,
            text="Modo de Preparação",
            font=FONTE_SECCAO,
            bg=COR_CARTAO,
            fg=COR_TERRACOTA,
        ).pack(anchor="w", pady=(0, 8))

        for numero, passo in enumerate(receita.passos, start=1):
            linha_passo = tk.Frame(corpo, bg=COR_CARTAO, pady=4)
            linha_passo.pack(fill="x")

            tk.Label(
                linha_passo,
                text=f"{numero}.",
                font=FONTE_NORMAL_NEGRITO,
                bg=COR_BEGE,
                fg=COR_TERRACOTA,
                width=3,
                pady=2,
            ).pack(side="left", anchor="n", padx=(0, 10))

            tk.Label(
                linha_passo,
                text=passo,
                font=FONTE_NORMAL,
                bg=COR_CARTAO,
                fg=COR_TEXTO,
                wraplength=520,
                justify="left",
            ).pack(side="left", fill="x", expand=True)

        # Notas opcionais
        if receita.notas:
            caixa_nota = tk.Frame(
                corpo,
                bg=COR_FUNDO,
                highlightbackground=COR_BORDA,
                highlightthickness=1,
                padx=12,
                pady=10,
            )
            caixa_nota.pack(fill="x", pady=(16, 4))
            tk.Label(
                caixa_nota,
                text=f"Dica: {receita.notas}",
                font=FONTE_PEQUENA,
                bg=COR_FUNDO,
                fg=COR_TEXTO_SUAVE,
                wraplength=540,
                justify="left",
            ).pack(anchor="w")

        self.painel_detalhe.ir_para_topo()

    def _ajustar_porcoes_delta(self, delta: int) -> None:
        if not self.receita_selecionada:
            return
        novo_valor = max(MIN_PORCOES, min(MAX_PORCOES, self.porcoes_atuais + delta))
        self._definir_porcoes(novo_valor)

    def _aplicar_porcoes_digitadas(self) -> None:
        if not self.receita_selecionada:
            return
        try:
            porcoes = validar_porcoes(self.var_porcoes_detalhe.get())
        except ValueError as exc:
            messagebox.showwarning("Porções inválidas", str(exc), parent=self)
            self.var_porcoes_detalhe.set(str(self.porcoes_atuais))
            return
        self._definir_porcoes(porcoes)

    def _definir_porcoes(self, porcoes: int) -> None:
        self.porcoes_atuais = porcoes
        self._renderizar_detalhe_receita()

    # ------------------------------------------------------------------
    # CRUD de receitas (Criar, Editar, Apagar)
    # ------------------------------------------------------------------

    def _abrir_nova_receita(self) -> None:
        DialogoReceita(
            self,
            receitas_existentes=self.receitas,
            ao_guardar=self._ao_guardar_receita,
        )

    def _abrir_editar_receita(self) -> None:
        if not self.receita_selecionada:
            return
        DialogoReceita(
            self,
            receitas_existentes=self.receitas,
            ao_guardar=self._ao_guardar_receita,
            receita_editar=self.receita_selecionada,
        )

    def _ao_guardar_receita(self, receita: Receita, edicao: bool) -> None:
        if edicao:
            for idx, r in enumerate(self.receitas):
                if r.id == receita.id:
                    self.receitas[idx] = receita
                    break
            self.lista_compras.atualizar_receita_se_presente(receita)
        else:
            self.receitas.append(receita)

        if not self._persistir_receitas():
            return

        self.receita_selecionada = receita
        self.porcoes_atuais = receita.porcoes
        self._aplicar_pesquisa()
        if self.tree_receitas.exists(receita.id):
            self.tree_receitas.selection_set(receita.id)
            self.tree_receitas.see(receita.id)
        self._renderizar_detalhe_receita()
        self._atualizar_aba_compras()

    def _apagar_receita_atual(self) -> None:
        receita = self.receita_selecionada
        if not receita:
            return
        confirmar = messagebox.askyesno(
            "Confirmar eliminação",
            f"Tem a certeza de que pretende apagar a receita '{receita.nome}'?",
            parent=self,
        )
        if not confirmar:
            return

        self.receitas = [r for r in self.receitas if r.id != receita.id]
        self.lista_compras.remover_receita(receita.id)
        if not self._persistir_receitas():
            return

        self.receita_selecionada = None
        self._aplicar_pesquisa()
        if self.resultados_atuais:
            primeiro_id = self.resultados_atuais[0].receita.id
            self.tree_receitas.selection_set(primeiro_id)
            self._selecionar_receita_por_id(primeiro_id)
        else:
            self._mostrar_estado_vazio_detalhe()
        self._atualizar_aba_compras()

    # ------------------------------------------------------------------
    # Lista de compras
    # ------------------------------------------------------------------

    def _adicionar_atual_lista_compras(self) -> None:
        if not self.receita_selecionada:
            return
        # Garante que qualquer valor digitado no campo de porções é validado primeiro
        try:
            porcoes = validar_porcoes(self.var_porcoes_detalhe.get())
        except ValueError as exc:
            messagebox.showwarning("Porções inválidas", str(exc), parent=self)
            self.var_porcoes_detalhe.set(str(self.porcoes_atuais))
            return

        self.porcoes_atuais = porcoes
        self.lista_compras.adicionar_receita(self.receita_selecionada, porcoes)
        self._atualizar_aba_compras()

        sufixo = "porção" if porcoes == 1 else "porções"
        messagebox.showinfo(
            "Adicionada à Lista de Compras",
            f"'{self.receita_selecionada.nome}' ({porcoes} {sufixo}) foi adicionada à lista de compras.",
            parent=self,
        )

    def _atualizar_aba_compras(self) -> None:
        total_rec = self.lista_compras.total_receitas
        sufixo_rec = "receita" if total_rec == 1 else "receitas"
        self.notebook.tab(self.aba_compras, text=f"  Lista de Compras ({total_rec})  ")
        self.lbl_badge_compras.configure(text=f"Lista de Compras: {total_rec} {sufixo_rec}")

        # Atualiza receitas selecionadas
        for widget in self.frame_receitas_compras.winfo_children():
            widget.destroy()

        selecoes = self.lista_compras.selecoes
        if not selecoes:
            tk.Label(
                self.frame_receitas_compras,
                text="Ainda não adicionou receitas. Abra uma receita no separador 'Receitas' e clique em '+ Lista de Compras'.",
                font=FONTE_NORMAL,
                bg=COR_CARTAO,
                fg=COR_TEXTO_SUAVE,
            ).pack(anchor="w", pady=4)
        else:
            for receita, porcoes in selecoes:
                linha = tk.Frame(
                    self.frame_receitas_compras,
                    bg=COR_FUNDO,
                    highlightbackground=COR_BORDA,
                    highlightthickness=1,
                    padx=10,
                    pady=5,
                )
                linha.pack(fill="x", pady=2)
                sufixo = "porção" if porcoes == 1 else "porções"
                tk.Label(
                    linha,
                    text=f"{receita.nome} — {porcoes} {sufixo}",
                    font=FONTE_NORMAL_NEGRITO,
                    bg=COR_FUNDO,
                    fg=COR_TEXTO,
                ).pack(side="left")

                tk.Button(
                    linha,
                    text="Remover",
                    command=lambda rid=receita.id: self._remover_receita_compras(rid),
                    bg="#F8E2E2",
                    fg=COR_PERIGO,
                    relief="flat",
                    padx=8,
                    pady=2,
                    cursor="hand2",
                    font=FONTE_PEQUENA,
                ).pack(side="right")

        # Atualiza ingredientes agregados
        for widget in self.painel_itens_compras.conteudo.winfo_children():
            widget.destroy()

        itens = self.lista_compras.gerar_itens()
        if not itens:
            tk.Label(
                self.painel_itens_compras.conteudo,
                text="Os ingredientes das receitas escolhidas aparecerão aqui somados automaticamente.",
                font=FONTE_NORMAL,
                bg=COR_CARTAO,
                fg=COR_TEXTO_SUAVE,
                pady=40,
            ).pack(expand=True)
            self.lbl_resumo_compras.configure(text="Nenhum ingrediente na lista.")
            return

        faltam = sum(1 for item in itens if not item.comprado)
        self.lbl_resumo_compras.configure(
            text=f"Faltam {faltam} de {len(itens)} ingredientes por comprar"
        )

        for item in itens:
            linha = tk.Frame(self.painel_itens_compras.conteudo, bg=COR_CARTAO, pady=4, padx=4)
            linha.pack(fill="x")

            var_check = tk.BooleanVar(value=item.comprado)
            fonte_item = FONTE_RISCADA if item.comprado else FONTE_NORMAL
            cor_item = COR_TEXTO_SUAVE if item.comprado else COR_TEXTO

            chk = tk.Checkbutton(
                linha,
                text=f"  {item.nome} — {item.quantidade_formatada}",
                variable=var_check,
                command=lambda ch=item.chave, v=var_check: self._alternar_item_compra(ch, v.get()),
                bg=COR_CARTAO,
                activebackground=COR_CARTAO,
                fg=cor_item,
                font=fonte_item,
                cursor="hand2",
                anchor="w",
            )
            chk.pack(side="left")

            origens_txt = ", ".join(item.origens)
            tk.Label(
                linha,
                text=origens_txt,
                font=FONTE_PEQUENA,
                bg=COR_CARTAO,
                fg=COR_TEXTO_SUAVE,
            ).pack(side="right", padx=(10, 4))

            tk.Frame(self.painel_itens_compras.conteudo, bg="#F1EAE0", height=1).pack(fill="x")

    def _alternar_item_compra(self, chave: str, estado: bool) -> None:
        self.lista_compras.definir_marcado(chave, estado)
        self._atualizar_aba_compras()

    def _remover_receita_compras(self, receita_id: str) -> None:
        self.lista_compras.remover_receita(receita_id)
        self._atualizar_aba_compras()

    def _desmarcar_todos_compras(self) -> None:
        self.lista_compras.desmarcar_todos()
        self._atualizar_aba_compras()

    def _limpar_lista_compras(self) -> None:
        if self.lista_compras.total_receitas == 0:
            return
        confirmar = messagebox.askyesno(
            "Limpar Lista de Compras",
            "Tem a certeza de que pretende remover todas as receitas da lista de compras?",
            parent=self,
        )
        if confirmar:
            self.lista_compras.limpar()
            self._atualizar_aba_compras()

    def _exportar_lista_compras(self) -> None:
        if self.lista_compras.total_receitas == 0:
            messagebox.showinfo(
                "Lista vazia",
                "Adicione pelo menos uma receita antes de exportar a lista de compras.",
                parent=self,
            )
            return

        caminho_str = filedialog.asksaveasfilename(
            parent=self,
            title="Guardar Lista de Compras",
            defaultextension=".txt",
            initialfile="lista_compras.txt",
            filetypes=[("Ficheiros de texto", "*.txt"), ("Todos os ficheiros", "*.*")],
        )
        if not caminho_str:
            return

        try:
            self.lista_compras.guardar_ficheiro_txt(Path(caminho_str))
        except OSError as exc:
            messagebox.showerror(
                "Erro ao exportar",
                f"Não foi possível guardar o ficheiro:\n{exc}",
                parent=self,
            )
            return

        messagebox.showinfo(
            "Lista exportada",
            f"Lista de compras guardada com sucesso em:\n{caminho_str}",
            parent=self,
        )
