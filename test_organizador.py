"""
Testes do organizador. Cada teste cria uma pasta temporária com arquivos de mentira.
Rodar com: python -m unittest -v
"""

import logging
import os
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

import organizador as org

logging.disable(logging.CRITICAL)   # não poluir a saída dos testes


class TestOrganizador(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.pasta = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def criar(self, *nomes):
        for nome in nomes:
            (self.pasta / nome).write_text(f"conteúdo de {nome}")

    def nomes_na_raiz(self):
        return sorted(p.name for p in self.pasta.iterdir())

    def test_categoria(self):
        self.assertEqual(org.categoria(Path("foto.JPG")), "Imagens")   # maiúscula também
        self.assertEqual(org.categoria(Path("peca.stl")), "Modelos3D")
        self.assertEqual(org.categoria(Path("sem_extensao")), "Outros")

    def test_organiza_por_tipo(self):
        self.criar("foto.png", "relatorio.pdf", "notas.csv", "coisa.xyz")
        org.executar(self.pasta, org.planejar(self.pasta, "tipo"))

        self.assertTrue((self.pasta / "Imagens" / "foto.png").exists())
        self.assertTrue((self.pasta / "Documentos" / "relatorio.pdf").exists())
        self.assertTrue((self.pasta / "Planilhas" / "notas.csv").exists())
        self.assertTrue((self.pasta / "Outros" / "coisa.xyz").exists())

    def test_simulacao_nao_mexe_em_nada(self):
        self.criar("a.png", "b.pdf")
        antes = self.nomes_na_raiz()
        qtd = org.executar(self.pasta, org.planejar(self.pasta), simular=True)
        self.assertEqual(qtd, 2)
        self.assertEqual(self.nomes_na_raiz(), antes)

    def test_nome_repetido_nao_sobrescreve(self):
        (self.pasta / "Imagens").mkdir()
        (self.pasta / "Imagens" / "foto.png").write_text("a que já estava lá")
        self.criar("foto.png")

        org.executar(self.pasta, org.planejar(self.pasta))
        self.assertEqual((self.pasta / "Imagens" / "foto.png").read_text(), "a que já estava lá")
        self.assertTrue((self.pasta / "Imagens" / "foto (1).png").exists())

    def test_ignora_subpastas_e_ocultos(self):
        self.criar("a.png", ".escondido.txt")
        (self.pasta / "minha_pasta").mkdir()
        plano = org.planejar(self.pasta)
        self.assertEqual([o.name for o, d in plano], ["a.png"])

    def test_organiza_por_data(self):
        self.criar("velho.txt")
        data = datetime(2024, 3, 15, 10, 0).timestamp()
        os.utime(self.pasta / "velho.txt", (data, data))   # muda a data de modificação

        org.executar(self.pasta, org.planejar(self.pasta, "data"))
        self.assertTrue((self.pasta / "2024" / "03" / "velho.txt").exists())

    def test_desfazer(self):
        self.criar("foto.png", "texto.txt", "musica.mp3")
        antes = self.nomes_na_raiz()

        org.executar(self.pasta, org.planejar(self.pasta))
        self.assertNotEqual(self.nomes_na_raiz(), antes)

        voltaram = org.desfazer(self.pasta)
        self.assertEqual(voltaram, 3)
        self.assertEqual(self.nomes_na_raiz(), antes)   # pastas vazias e histórico foram apagados

    def test_desfazer_nao_apaga_pasta_vazia_do_usuario(self):
        (self.pasta / "pasta_vazia_minha").mkdir()
        self.criar("a.png")
        org.executar(self.pasta, org.planejar(self.pasta, "data"))
        org.desfazer(self.pasta)
        self.assertTrue((self.pasta / "pasta_vazia_minha").is_dir())
        self.assertEqual(self.nomes_na_raiz(), ["a.png", "pasta_vazia_minha"])   # ano/mês sumiram

    def test_desfazer_sem_historico(self):
        self.assertEqual(org.desfazer(self.pasta), 0)

    def test_linha_de_comando(self):
        self.criar("a.png")
        org.main([str(self.pasta), "--quieto"])
        self.assertTrue((self.pasta / "Imagens" / "a.png").exists())


if __name__ == "__main__":
    unittest.main()
