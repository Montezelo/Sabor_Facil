"""Ponto de entrada da aplicação SaborFácil.

Execução:
    python main.py
"""

from __future__ import annotations

import sys


def main() -> None:
    """Inicia a interface gráfica da aplicação SaborFácil."""
    try:
        from ui import SaborFacilApp
    except ImportError as exc:
        print(
            "Erro ao iniciar a interface gráfica (Tkinter).\n"
            "Certifique-se de que o Python foi instalado com suporte a Tkinter.\n"
            f"Detalhes técnicos: {exc}",
            file=sys.stderr,
        )
        sys.exit(1)

    app = SaborFacilApp()
    app.mainloop()


if __name__ == "__main__":
    main()
