"""Ponto de entrada.

    python3 main.py            abre o menu no terminal
    python3 main.py --web      sobe o front-end em http://127.0.0.1:8000
    python3 main.py --demo     cadastra dados de exemplo (só com o banco vazio)
"""

import argparse

import cli
import servidor
from sistema import Sistema

EXEMPLOS = [
    ("Marina Azevedo", "iPhone 11", "Tela trincada", "480"),
    ("Caio Brandão", "Notebook Dell Inspiron", "Não liga", "350"),
    ("Érica Nakamura", "Galaxy S21", "Bateria viciada", "220"),
    ("Otávio Reis", "PlayStation 4", "Superaquecendo", "180"),
    ("Bianca Furtado", "MacBook Air 2019", "Teclado falhando", "690"),
    ("Thiago Lemos", "Moto G52", "Conector de carga solto", "120"),
    ("Ana Clara Prado", "iPad 9", "Vidro quebrado", "540"),
    ("Rafael Quintana", "Xbox Series S", "Sem imagem", "260"),
    ("Luísa Mendonça", "Notebook Lenovo IdeaPad", "Dobradiça quebrada", "310"),
    ("Diego Sampaio", "Redmi Note 12", "Câmera embaçada", "150"),
]


def popular(sistema):
    if sum(sistema.resumo().values()) > 0:
        print("O banco já tem ordens; nada foi cadastrado.")
        return
    for exemplo in EXEMPLOS:
        sistema.abrir_ordem(*exemplo)
    primeira = sistema.chamar_proxima()
    sistema.anotar(primeira["id"], "Orçamento aprovado pelo cliente por telefone.")
    sistema.anotar(primeira["id"], "Peça encomendada, chega em dois dias.")
    sistema.concluir(primeira["id"])
    segunda = sistema.chamar_proxima()
    sistema.anotar(segunda["id"], "Fonte testada, defeito está na placa.")
    sistema.chamar_proxima()
    print("{} ordens de exemplo cadastradas.".format(len(EXEMPLOS)))


def main():
    argumentos = argparse.ArgumentParser(description="Bancada: ordens de serviço")
    argumentos.add_argument("--web", action="store_true", help="sobe o front-end")
    argumentos.add_argument("--demo", action="store_true", help="cadastra dados de exemplo")
    argumentos.add_argument("--porta", type=int, default=8000)
    argumentos.add_argument("--banco", default="bancada.db", help="arquivo SQLite")
    opcoes = argumentos.parse_args()

    sistema = Sistema(opcoes.banco)
    try:
        if opcoes.demo:
            popular(sistema)
        if opcoes.web:
            servidor.executar(sistema, opcoes.porta)
        elif not opcoes.demo:
            cli.executar(sistema)
    finally:
        sistema.banco.fechar()


if __name__ == "__main__":
    main()
