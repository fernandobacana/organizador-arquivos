# Organizador de Arquivos

Script em Python que arruma uma pasta bagunçada (tipo a de Downloads), separando os arquivos em subpastas **por tipo** ou **por data**.
Tem modo simulação, pra ver antes o que vai acontecer, e dá pra desfazer.

## Exemplo

Antes:

```
Downloads/
├── foto_formatura.jpg
├── notas.xlsx
├── setup.exe
├── suporte_celular.gcode
├── suporte_celular.stl
└── Trabalho CCD110.pdf
```

```bash
python organizador.py ~/Downloads
```

Depois:

```
Downloads/
├── Documentos/Trabalho CCD110.pdf
├── Imagens/foto_formatura.jpg
├── Instaladores/setup.exe
├── Modelos3D/suporte_celular.gcode
├── Modelos3D/suporte_celular.stl
└── Planilhas/notas.xlsx
```

(A pasta `Modelos3D` existe porque eu vivo baixando `.stl` e `.gcode` pra impressora 3D.)

## Como usar

Não precisa instalar nada, só Python 3.9 ou mais novo.

```bash
python organizador.py PASTA --simular          # mostra o que faria, sem mover nada
python organizador.py PASTA                    # organiza por tipo
python organizador.py PASTA --modo data        # organiza em ano/mês (ex: 2026/12)
python organizador.py PASTA --desfazer         # volta tudo como estava
python organizador.py --help
```

## Cuidados que o script toma

- **Não sobrescreve nada.** Se já existe `Imagens/foto.png`, o novo vira `foto (1).png`.
- **Só mexe nos arquivos da própria pasta.** Subpastas e arquivos ocultos ficam onde estão.
- **Desfazer:** cada organização salva um `.organizador_historico.json` com o que foi movido. O `--desfazer` usa esse arquivo pra devolver tudo e apaga só as pastas que ele mesmo criou.
- O modo por data usa a **data de modificação** do arquivo, porque a data de criação não funciona igual em todo sistema operacional.

## Testes

```bash
python -m unittest -v
```

Os 10 testes criam pastas temporárias com arquivos de mentira, então não mexem em nada seu.

## O que usei

- `pathlib` pra lidar com caminhos (funciona igual no Windows e no Linux)
- `argparse` pra linha de comando
- `logging` pras mensagens (`-q` mostra só avisos)
- `shutil.move`, `json` e `unittest` com `tempfile`
