"""
Organiza os arquivos de uma pasta em subpastas, por tipo ou por data.

Exemplos:
    python organizador.py ~/Downloads --simular      # só mostra o que faria
    python organizador.py ~/Downloads                # organiza por tipo
    python organizador.py ~/Downloads --modo data    # organiza em 2026/12, 2026/11...
    python organizador.py ~/Downloads --desfazer     # volta tudo pro lugar
"""

import argparse
import json
import logging
import shutil
from datetime import datetime
from pathlib import Path

HISTORICO = ".organizador_historico.json"

# extensão -> pasta
CATEGORIAS = {
    "Imagens": {".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg", ".heic", ".bmp"},
    "Documentos": {".pdf", ".doc", ".docx", ".txt", ".odt", ".rtf", ".md"},
    "Planilhas": {".xls", ".xlsx", ".csv", ".ods"},
    "Apresentacoes": {".ppt", ".pptx", ".odp"},
    "Audio": {".mp3", ".wav", ".ogg", ".m4a", ".flac"},
    "Videos": {".mp4", ".mkv", ".mov", ".avi", ".webm"},
    "Compactados": {".zip", ".rar", ".7z", ".tar", ".gz"},
    "Codigo": {".py", ".c", ".h", ".js", ".html", ".css", ".sql", ".ipynb", ".java"},
    "Modelos3D": {".stl", ".3mf", ".obj", ".step", ".gcode"},   # coisa de impressão 3D
    "Instaladores": {".exe", ".msi", ".dmg", ".deb"},
}

log = logging.getLogger("organizador")


def categoria(arquivo: Path) -> str:
    ext = arquivo.suffix.lower()
    for nome, extensoes in CATEGORIAS.items():
        if ext in extensoes:
            return nome
    return "Outros"


def pasta_por_data(arquivo: Path) -> Path:
    # usa a data da última modificação (a de criação não é confiável em todo sistema)
    data = datetime.fromtimestamp(arquivo.stat().st_mtime)
    return Path(f"{data.year}") / f"{data.month:02d}"


def nome_livre(destino: Path, ja_usados: set) -> Path:
    """Se já existe um arquivo com esse nome, vira 'nome (1).ext', 'nome (2).ext'..."""
    if not destino.exists() and destino not in ja_usados:
        return destino
    n = 1
    while True:
        candidato = destino.with_name(f"{destino.stem} ({n}){destino.suffix}")
        if not candidato.exists() and candidato not in ja_usados:
            return candidato
        n += 1


def planejar(pasta: Path, modo: str = "tipo") -> list:
    """Monta a lista de (origem, destino) sem mexer em nada."""
    plano = []
    usados = set()

    for arquivo in sorted(pasta.iterdir()):
        # só arquivos da própria pasta; ignora subpastas, ocultos e o histórico
        if not arquivo.is_file() or arquivo.name.startswith("."):
            continue

        if modo == "tipo":
            subpasta = Path(categoria(arquivo))
        else:
            subpasta = pasta_por_data(arquivo)

        destino = nome_livre(pasta / subpasta / arquivo.name, usados)
        usados.add(destino)
        plano.append((arquivo, destino))

    return plano


def executar(pasta: Path, plano: list, simular: bool = False) -> int:
    if not plano:
        log.info("Nada pra organizar em %s", pasta)
        return 0

    movidos = []
    for origem, destino in plano:
        relativo = destino.relative_to(pasta)
        if simular:
            log.info("[simulação] %s -> %s", origem.name, relativo)
            continue
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(origem), str(destino))
        movidos.append({"de": origem.name, "para": str(relativo)})
        log.info("%s -> %s", origem.name, relativo)

    if not simular:
        # guarda o que foi feito pra poder desfazer depois
        historico = {"data": datetime.now().isoformat(timespec="seconds"), "movidos": movidos}
        (pasta / HISTORICO).write_text(json.dumps(historico, ensure_ascii=False, indent=2), encoding="utf-8")

    log.info("%d arquivo(s) %s", len(plano), "seriam movidos" if simular else "movidos")
    return len(plano)


def desfazer(pasta: Path) -> int:
    arq_historico = pasta / HISTORICO
    if not arq_historico.exists():
        log.warning("Não tem nada pra desfazer em %s", pasta)
        return 0

    historico = json.loads(arq_historico.read_text(encoding="utf-8"))
    voltaram = 0
    for item in reversed(historico["movidos"]):
        atual = pasta / item["para"]
        original = pasta / item["de"]
        if not atual.exists():
            log.warning("Sumiu: %s (pulando)", item["para"])
            continue
        if original.exists():
            log.warning("Já existe %s na pasta, não vou sobrescrever", item["de"])
            continue
        shutil.move(str(atual), str(original))
        voltaram += 1

    # apaga só as pastas que o organizador usou e que ficaram vazias
    # (uma pasta vazia que já era sua continua lá)
    usadas = set()
    for item in historico["movidos"]:
        sub = (pasta / item["para"]).parent
        while sub != pasta:
            usadas.add(sub)
            sub = sub.parent
    for sub in sorted(usadas, key=lambda p: len(p.parts), reverse=True):   # de dentro pra fora
        if sub.is_dir() and not any(sub.iterdir()):
            sub.rmdir()

    arq_historico.unlink()
    log.info("%d arquivo(s) voltaram pro lugar", voltaram)
    return voltaram


def main(argv=None):
    parser = argparse.ArgumentParser(description="Organiza os arquivos de uma pasta por tipo ou por data.")
    parser.add_argument("pasta", type=Path, help="pasta que vai ser organizada")
    parser.add_argument("--modo", choices=["tipo", "data"], default="tipo",
                        help="tipo = Imagens, Documentos...; data = ano/mês (padrão: tipo)")
    parser.add_argument("--simular", action="store_true", help="só mostra o que faria, sem mover nada")
    parser.add_argument("--desfazer", action="store_true", help="desfaz a última organização")
    parser.add_argument("-q", "--quieto", action="store_true", help="mostra só avisos e erros")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.WARNING if args.quieto else logging.INFO, format="%(message)s")

    pasta = args.pasta.expanduser().resolve()
    if not pasta.is_dir():
        parser.error(f"{pasta} não é uma pasta")

    if args.desfazer:
        desfazer(pasta)
    else:
        executar(pasta, planejar(pasta, args.modo), args.simular)


if __name__ == "__main__":
    main()
