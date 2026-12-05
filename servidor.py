"""Servidor do front-end: página estática + API JSON, só com a biblioteca padrão."""

import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import ordenacao
from sistema import CAMPOS, SITUACOES, ErroDeNegocio

PAGINA = Path(__file__).parent / "web" / "index.html"


def _estado(sistema):
    return {
        "fila": sistema.fila(),
        "bancada": sistema.na_bancada(),
        "acoes": sistema.acoes(),
        "resumo": sistema.resumo(),
        "linha": sistema.linha_do_tempo(),
    }


def _opcoes():
    return {
        "campos": {chave: rotulo for chave, (rotulo, _) in CAMPOS.items()},
        "situacoes": SITUACOES,
        "algoritmos": {
            chave: {"nome": info["nome"], "tempo": info["tempo"], "espaco": info["espaco"]}
            for chave, info in ordenacao.ALGORITMOS.items()
        },
    }


def criar_manipulador(sistema):
    class Manipulador(BaseHTTPRequestHandler):
        def log_message(self, formato, *argumentos):
            pass

        def _responder(self, codigo, corpo, tipo="application/json; charset=utf-8"):
            if not isinstance(corpo, bytes):
                corpo = json.dumps(corpo, ensure_ascii=False).encode("utf-8")
            self.send_response(codigo)
            self.send_header("Content-Type", tipo)
            self.send_header("Content-Length", str(len(corpo)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(corpo)

        def _corpo(self):
            tamanho = int(self.headers.get("Content-Length") or 0)
            if tamanho == 0:
                return {}
            try:
                dados = json.loads(self.rfile.read(tamanho).decode("utf-8"))
            except ValueError:
                raise ErroDeNegocio("Requisição inválida.")
            if not isinstance(dados, dict):
                raise ErroDeNegocio("Requisição inválida.")
            return dados

        def do_GET(self):
            url = urlparse(self.path)
            try:
                if url.path == "/":
                    self._responder(200, PAGINA.read_bytes(), "text/html; charset=utf-8")
                elif url.path == "/api/estado":
                    self._responder(200, _estado(sistema))
                elif url.path == "/api/opcoes":
                    self._responder(200, _opcoes())
                elif url.path == "/api/consulta":
                    filtros = parse_qs(url.query)
                    self._responder(200, sistema.consultar(
                        filtros.get("campo", ["id"])[0],
                        filtros.get("sentido", ["crescente"])[0] == "decrescente",
                        filtros.get("algoritmo", ["merge"])[0],
                    ))
                else:
                    self._responder(404, {"erro": "Não encontrado."})
            except ErroDeNegocio as erro:
                self._responder(400, {"erro": str(erro)})

        def do_POST(self):
            rota = urlparse(self.path).path
            try:
                dados = self._corpo()
                mensagem = None
                if rota == "/api/ordens":
                    ordem = sistema.abrir_ordem(
                        dados.get("cliente"), dados.get("aparelho"),
                        dados.get("defeito"), dados.get("valor", ""))
                    mensagem = "OS #{} aberta e colocada no fim da fila.".format(ordem["id"])
                elif rota == "/api/chamar":
                    ordem = sistema.chamar_proxima()
                    mensagem = "OS #{} foi para a bancada.".format(ordem["id"])
                elif rota == "/api/concluir":
                    ordem = sistema.concluir(dados.get("id"))
                    mensagem = "OS #{} concluída.".format(ordem["id"])
                elif rota == "/api/anotar":
                    sistema.anotar(dados.get("id"), dados.get("texto"))
                    mensagem = "Anotação registrada."
                elif rota == "/api/desfazer":
                    mensagem = "Desfeito: " + sistema.desfazer()
                elif rota == "/api/linha/abrir":
                    sistema.abrir_linha_do_tempo(dados.get("id"))
                elif rota == "/api/linha/mover":
                    sistema.mover_linha_do_tempo(dados.get("direcao"))
                elif rota == "/api/linha/fechar":
                    sistema.fechar_linha_do_tempo()
                else:
                    self._responder(404, {"erro": "Não encontrado."})
                    return
                resposta = _estado(sistema)
                resposta["mensagem"] = mensagem
                self._responder(200, resposta)
            except ErroDeNegocio as erro:
                self._responder(400, {"erro": str(erro)})

    return Manipulador


def executar(sistema, porta=8000):
    # Um atendimento por vez: as estruturas em memória não precisam de trava.
    servidor = HTTPServer(("127.0.0.1", porta), criar_manipulador(sistema))
    print("Bancada no ar em http://127.0.0.1:{}  (Ctrl+C para encerrar)".format(porta))
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print()
    finally:
        servidor.server_close()
