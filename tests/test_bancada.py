"""Testes: python3 -m unittest discover -s tests"""

import os
import random
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import ordenacao  # noqa: E402
from estruturas import Fila, FilaVazia, ListaDupla, Pilha, PilhaVazia  # noqa: E402
from sistema import ErroDeNegocio, Sistema, para_centavos  # noqa: E402


class TesteFila(unittest.TestCase):
    def test_sai_na_ordem_de_chegada(self):
        fila = Fila()
        for n in (1, 2, 3):
            fila.enfileirar(n)
        self.assertEqual([fila.desenfileirar() for _ in range(3)], [1, 2, 3])
        self.assertTrue(fila.esta_vazia())
        with self.assertRaises(FilaVazia):
            fila.desenfileirar()

    def test_remover_e_devolver(self):
        fila = Fila()
        for n in (1, 2, 3):
            fila.enfileirar(n)
        self.assertEqual(fila.remover(lambda n: n == 3), 3)
        fila.enfileirar(4)  # o fim precisa continuar certo depois de remover o último
        fila.devolver_ao_inicio(0)
        self.assertEqual(list(fila), [0, 1, 2, 4])
        self.assertEqual(len(fila), 4)


class TestePilha(unittest.TestCase):
    def test_sai_na_ordem_inversa(self):
        pilha = Pilha()
        for n in (1, 2, 3):
            pilha.empilhar(n)
        self.assertEqual(pilha.topo(), 3)
        self.assertEqual([pilha.desempilhar() for _ in range(3)], [3, 2, 1])
        with self.assertRaises(PilhaVazia):
            pilha.desempilhar()


class TesteListaDupla(unittest.TestCase):
    def test_anda_nos_dois_sentidos(self):
        lista = ListaDupla()
        for letra in "abc":
            lista.inserir_no_fim(letra)
        lista.ir_para_fim()
        self.assertEqual(lista.atual(), "c")
        self.assertFalse(lista.avancar())
        self.assertTrue(lista.voltar())
        self.assertTrue(lista.voltar())
        self.assertEqual((lista.atual(), lista.posicao()), ("a", 0))
        self.assertFalse(lista.voltar())
        self.assertTrue(lista.avancar())
        self.assertEqual(lista.atual(), "b")


class TesteOrdenacao(unittest.TestCase):
    def _em_ordem(self, vetor, decrescente):
        for i in range(len(vetor) - 1):
            if decrescente:
                self.assertGreaterEqual(vetor[i], vetor[i + 1])
            else:
                self.assertLessEqual(vetor[i], vetor[i + 1])

    def test_todos_os_algoritmos(self):
        gerador = random.Random(7)
        casos = [[], [1], [2, 1], [5] * 50, list(range(200)), list(range(200, 0, -1))]
        casos.append([gerador.randint(0, 50) for _ in range(500)])
        for info in ordenacao.ALGORITMOS.values():
            for caso in casos:
                for decrescente in (False, True):
                    resultado, _ = info["funcao"](caso, lambda n: n, decrescente)
                    self.assertEqual(len(resultado), len(caso))
                    self.assertEqual(sum(resultado), sum(caso))
                    self._em_ordem(resultado, decrescente)

    def test_merge_e_insertion_sao_estaveis(self):
        pares = [(1, "a"), (0, "b"), (1, "c"), (0, "d")]
        esperado = [(0, "b"), (0, "d"), (1, "a"), (1, "c")]
        for nome in ("merge", "insertion"):
            resultado, _ = ordenacao.ALGORITMOS[nome]["funcao"](pares, lambda p: p[0])
            self.assertEqual(resultado, esperado)


class TesteSistema(unittest.TestCase):
    def setUp(self):
        self.pasta = tempfile.TemporaryDirectory()
        self.caminho = os.path.join(self.pasta.name, "teste.db")
        self.sistema = Sistema(self.caminho)

    def tearDown(self):
        self.sistema.banco.fechar()
        self.pasta.cleanup()

    def _ids(self, ordens):
        return [ordem["id"] for ordem in ordens]

    def test_fluxo_e_desfazer(self):
        s = self.sistema
        for nome in ("Ana", "Bia", "Caio"):
            s.abrir_ordem(nome, "Celular", "Não liga", "100")
        self.assertEqual(self._ids(s.fila()), [1, 2, 3])

        self.assertEqual(s.chamar_proxima()["id"], 1)
        s.anotar(1, "Peça pedida")
        s.concluir(1)
        self.assertEqual(s.resumo(), {"aguardando": 2, "em_reparo": 0, "concluida": 1})

        s.desfazer()  # concluir
        self.assertEqual(self._ids(s.na_bancada()), [1])
        s.desfazer()  # anotar
        s.desfazer()  # chamar: a OS 1 volta para a frente
        self.assertEqual(self._ids(s.fila()), [1, 2, 3])
        s.desfazer()  # abrir a OS 3
        self.assertEqual(self._ids(s.fila()), [1, 2])
        self.assertEqual(len(s.acoes()), 2)

    def test_estado_sobrevive_ao_reinicio(self):
        s = self.sistema
        for nome in ("Ana", "Bia", "Caio"):
            s.abrir_ordem(nome, "Celular", "Não liga", "100")
        s.chamar_proxima()
        s.banco.fechar()

        self.sistema = Sistema(self.caminho)
        self.assertEqual(self._ids(self.sistema.fila()), [2, 3])
        self.assertEqual(self.sistema.acoes()[0]["tipo"], "chamar")
        self.sistema.desfazer()
        self.assertEqual(self._ids(self.sistema.fila()), [1, 2, 3])

    def test_linha_do_tempo(self):
        s = self.sistema
        s.abrir_ordem("Ana", "Celular", "Não liga", "100")
        s.chamar_proxima()
        s.anotar(1, "Peça pedida")
        estado = s.abrir_linha_do_tempo(1)
        self.assertEqual((estado["posicao"], estado["total"]), (3, 3))
        self.assertFalse(estado["tem_proximo"])
        estado = s.mover_linha_do_tempo("anterior")
        self.assertEqual(estado["evento"]["tipo"], "chamar")
        estado = s.mover_linha_do_tempo("inicio")
        self.assertFalse(estado["tem_anterior"])

    def test_consulta_ordenada(self):
        s = self.sistema
        for nome, valor in (("Érica", "300"), ("ana", "100"), ("Zeca", "200"), ("Bia", "50,50")):
            s.abrir_ordem(nome, "Celular", "Não liga", valor)
        for algoritmo in ordenacao.ALGORITMOS:
            por_nome = s.consultar("cliente", False, algoritmo)["ordens"]
            self.assertEqual([o["cliente"] for o in por_nome], ["ana", "Bia", "Érica", "Zeca"])
            por_valor = s.consultar("valor", True, algoritmo)["ordens"]
            self.assertEqual([o["valor_centavos"] for o in por_valor], [30000, 20000, 10000, 5050])

    def test_validacoes(self):
        s = self.sistema
        with self.assertRaises(ErroDeNegocio):
            s.abrir_ordem("", "Celular", "Não liga", "100")
        with self.assertRaises(ErroDeNegocio):
            s.abrir_ordem("Ana", "Celular", "Não liga", "abc")
        with self.assertRaises(ErroDeNegocio):
            s.chamar_proxima()
        with self.assertRaises(ErroDeNegocio):
            s.desfazer()
        with self.assertRaises(ErroDeNegocio):
            s.concluir(99)
        self.assertEqual(para_centavos("1.250,00"), 125000)
        self.assertEqual(para_centavos("R$ 99,9"), 9990)


if __name__ == "__main__":
    unittest.main()
