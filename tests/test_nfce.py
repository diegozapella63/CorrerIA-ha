"""1.145.0: leitura de cupom fiscal (NFC-e / NF-e) pelo Chrome virtual (CDP local) ou XML/HTML e envio ao InventarIA."""
import base64
import hashlib
import http.client
from http.server import ThreadingHTTPServer
import json
import os
import socket
import struct
import threading
import unittest
from unittest import mock

from tests.base import importar_servidor
S = importar_servidor()
import chrome  # noqa: E402
import nfce  # noqa: E402
import apps  # noqa: E402


HTML_EXEMPLO = """<!DOCTYPE html><html><head><title>Consulta Pública de NFCe</title></head><body>
<div class="txtCenter">
  <div id="u20" class="txtTopo">MERCADO EXEMPLO LTDA</div>
  <div class="text">CNPJ: 12.345.678/0001-90</div>
</div>
<table id="tabResult">
  <tr id="Item + 1">
    <td><span class="txtTit">CAFE TORRADO 500G</span><span class="RCod">(Código: 1001)</span>
      <br><span class="Rqtd"><strong>Qtde.:</strong>1</span><span class="RUN"><strong>UN: </strong>UN</span>
      <span class="RvlUnit"><strong>Vl. Unit.:</strong> 24,50</span></td>
    <td><span class="valor">24,50</span></td>
  </tr>
  <tr id="Item + 2">
    <td><span class="txtTit">CAFE TORRADO 500G</span><span class="RCod">(Código: 1001)</span>
      <br><span class="Rqtd"><strong>Qtde.:</strong>1</span><span class="RUN"><strong>UN: </strong>UN</span>
      <span class="RvlUnit"><strong>Vl. Unit.:</strong> 24,50</span></td>
    <td><span class="valor">24,50</span></td>
  </tr>
  <tr id="Item + 3">
    <td><span class="txtTit">BATATA INGLESA KG</span><span class="RCod">(Código: 2002)</span>
      <br><span class="Rqtd"><strong>Qtde.:</strong>1,25</span><span class="RUN"><strong>UN: </strong>KG</span>
      <span class="RvlUnit"><strong>Vl. Unit.:</strong> 6,00</span></td>
    <td><span class="valor">7,50</span></td>
  </tr>
  <tr id="Item + 4">
    <td><span class="txtTit">JARRA DE VIDRO 1L</span><span class="RCod">(Código: 3003)</span>
      <br><span class="Rqtd"><strong>Qtde.:</strong>1</span><span class="RUN"><strong>UN: </strong>UN</span>
      <span class="RvlUnit"><strong>Vl. Unit.:</strong> 32,90</span></td>
    <td><span class="valor">32,90</span></td>
  </tr>
</table>
<div id="totalNota">
  <div id="linhaTotal" class="linhaShade"><label>Valor a pagar R$:</label><span class="totalNumb txtMax">89,40</span></div>
</div>
<div id="infos">
  <li><strong>Número: </strong>12345<strong> Série: </strong>2<strong> Emissão: </strong>15/12/2026 10:15:00</li>
  <li><span class="chave">4226 1212 3456 7800 0190 6500 2000 0123 4510 0012 3456</span></li>
</div>
</body></html>"""

XML_EXEMPLO = """<?xml version="1.0" encoding="UTF-8"?>
<nfeProc xmlns="http://www.portalfiscal.inf.br/nfe" versao="4.00">
  <NFe><infNFe Id="NFe42261212345678000190650020000123451000123456" versao="4.00">
    <ide><nNF>12345</nNF><serie>2</serie><dhEmi>2026-12-15T10:15:00-03:00</dhEmi></ide>
    <emit><CNPJ>12345678000190</CNPJ><xNome>LOJA EXEMPLO LTDA</xNome><xFant>Loja Exemplo</xFant></emit>
    <det nItem="1"><prod><cProd>10</cProd><cEAN>7890000000011</cEAN><xProd>DETERGENTE NEUTRO 500ML</xProd><uCom>UN</uCom><qCom>3</qCom><vUnCom>2.50</vUnCom><vProd>7.50</vProd></prod></det>
    <det nItem="2"><prod><cProd>20</cProd><cEAN>SEM GTIN</cEAN><xProd>PANO DE PRATO ALGODAO</xProd><uCom>UN</uCom><qCom>2</qCom><vUnCom>9.00</vUnCom><vProd>18.00</vProd></prod></det>
    <total><ICMSTot><vNF>25.50</vNF></ICMSTot></total>
  </infNFe></NFe>
</nfeProc>"""


class _CdpFalso:
    """Servidor HTTP + WebSocket RFC 6455 local simulando o --remote-debugging-port do Chrome."""

    def __init__(self, html=HTML_EXEMPLO, url="https://sat.sef.sc.gov.br/nfce/consulta?p=4226", html_detalhe="", url_detalhe="https://sat.sef.sc.gov.br/tax.NET/Sat.NFe.Web/Consultas/Nfe_DetalheCert.aspx?rq=abc", detalhe_aberta=False):
        self.html = html
        self.url = url
        self.html_detalhe = html_detalhe
        self.url_detalhe = url_detalhe
        self.detalhe_aberta = detalhe_aberta
        self.cliques_detalhe = 0
        self.estados_janela = []
        self.fechadas = []
        self.abertas = []
        self.srv = socket.socket()
        self.srv.bind(("127.0.0.1", 0))
        self.srv.listen(8)
        self.porta = self.srv.getsockname()[1]
        threading.Thread(target=self._loop, daemon=True).start()

    def fechar(self):
        self.srv.close()

    def _loop(self):
        while True:
            try:
                c, _ = self.srv.accept()
            except OSError:
                return
            threading.Thread(target=self._atender, args=(c,), daemon=True).start()

    def _ws_enviar_srv(self, c, dados):
        n = len(dados)
        if n < 126:
            cab = bytes([0x81, n])
        elif n < 65536:
            cab = struct.pack("!BBH", 0x81, 126, n)
        else:
            cab = struct.pack("!BBQ", 0x81, 127, n)
        c.sendall(cab + dados)

    def _atender(self, c):
        with c:
            dados = b""
            while b"\r\n\r\n" not in dados:
                d = c.recv(4096)
                if not d:
                    return
                dados += d
            cab_b, _, resto = dados.partition(b"\r\n\r\n")
            linhas = cab_b.decode("latin-1").split("\r\n")
            metodo, caminho, _ = linhas[0].split(" ", 2)
            h = {k.strip().lower(): v.strip() for k, _, v in (x.partition(":") for x in linhas[1:])}
            if caminho.startswith("/devtools/"):
                chave = h["sec-websocket-key"]
                aceite = base64.b64encode(hashlib.sha1((chave + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode()).digest()).decode()
                c.sendall(f"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: {aceite}\r\n\r\n".encode())
                buf = bytearray(resto)
                msg = json.loads(chrome._ws_ler_mensagem(c, buf).decode("utf-8"))
                m = msg.get("method")
                if m == "Browser.getWindowForTarget":
                    resp = {"id": msg["id"], "result": {"windowId": 7}}
                elif m == "Browser.setWindowBounds":
                    st_w = ((msg.get("params") or {}).get("bounds") or {}).get("windowState")
                    if st_w:
                        self.estados_janela.append(st_w)
                    resp = {"id": msg["id"], "result": {}}
                elif m == "Runtime.evaluate":
                    expr = str((msg.get("params") or {}).get("expression") or "")
                    aba_id = caminho.rsplit("/", 1)[-1]
                    if "btnVerDetalhe" in expr:
                        self.cliques_detalhe += 1
                        if self.html_detalhe:
                            self.detalhe_aberta = True
                        resp = {"id": msg["id"], "result": {"result": {"type": "boolean", "value": bool(self.html_detalhe)}}}
                    elif aba_id == "nf_det" and self.html_detalhe:
                        resp = {"id": msg["id"], "result": {"result": {"type": "object", "value": {"url": self.url_detalhe, "title": "NF-e Detalhada", "html": self.html_detalhe}}}}
                    else:
                        resp = {"id": msg["id"], "result": {"result": {"type": "object", "value": {"url": self.url, "title": "NFC-e", "html": self.html}}}}
                else:
                    if m == "Page.navigate":
                        self.url = (msg.get("params") or {}).get("url") or self.url
                        self.abertas.append(self.url)
                    resp = {"id": msg["id"], "result": {}}
                self._ws_enviar_srv(c, json.dumps(resp).encode("utf-8"))
                return
            if caminho == "/json/list":
                lista = [
                    {"id": "yt1", "type": "page", "title": "YouTube", "url": "https://www.youtube.com/", "webSocketDebuggerUrl": f"ws://127.0.0.1:{self.porta}/devtools/page/yt1"},
                    {"id": "nf1", "type": "page", "title": "NFCe", "url": self.url, "webSocketDebuggerUrl": f"ws://127.0.0.1:{self.porta}/devtools/page/nf1"},
                ]
                if self.detalhe_aberta and self.html_detalhe:
                    lista.append({"id": "nf_det", "type": "page", "title": "NF-e Detalhada", "url": self.url_detalhe, "webSocketDebuggerUrl": f"ws://127.0.0.1:{self.porta}/devtools/page/nf_det"})
                corpo = json.dumps(lista).encode()
            elif caminho == "/json/version":
                corpo = json.dumps({"webSocketDebuggerUrl": f"ws://127.0.0.1:{self.porta}/devtools/browser/1"}).encode()
            elif caminho.startswith("/json/close/"):
                aid = caminho.rsplit("/", 1)[-1]
                self.fechadas.append(aid)
                corpo = b"\"Target is closing\""
            elif caminho.startswith("/json/new?"):
                u = chrome.urllib.parse.unquote(caminho.split("?", 1)[1])
                self.url = u
                self.abertas.append(u)
                corpo = json.dumps({"id": "nf2", "type": "page", "url": u, "webSocketDebuggerUrl": f"ws://127.0.0.1:{self.porta}/devtools/page/nf2"}).encode()
            else:
                corpo = b"[]"
            c.sendall(f"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: {len(corpo)}\r\nConnection: close\r\n\r\n".encode() + corpo)


class TestNfceParser(unittest.TestCase):
    def test_normalizar_url_e_chave(self):
        r = nfce.normalizar_destino("https://sat.sef.sc.gov.br/nfce/consulta?p=42261212345678000190650020000123451000123456|2|1|1|ABC")
        self.assertTrue(r["url"].startswith("https://sat.sef.sc.gov.br/"))
        self.assertEqual(len(r["chave"]), 44)
        self.assertTrue(nfce.eh_url_nota(r["url"]))

        # chave de 44 dígitos SC (modelo 65) e NF-e (modelo 55)
        r_sc = nfce.normalizar_destino("4226 1212 3456 7800 0190 6500 2000 0123 4510 0012 3456")
        self.assertEqual(r_sc["url"], "https://sat.sef.sc.gov.br/nfce/consulta")
        r_nfe = nfce.normalizar_destino("42261212345678000190550020000123451000123456")
        self.assertEqual(r_nfe["url"], nfce.PORTAL_NFE_NACIONAL)

        # rejeita esquemas perigosos e IPs privados
        for ruim in ("", "file:///etc/passwd", "javascript:alert(1)", "http://127.0.0.1/x", "http://192.168.1.1/nota", "texto solto"):
            with self.assertRaises(ValueError):
                nfce.normalizar_destino(ruim)

    def test_parse_html_agrupa_e_sugere_destino(self):
        nota = nfce.parse_conteudo(HTML_EXEMPLO)
        self.assertEqual(nota["origem"], "html")
        self.assertEqual(nota["emitente"], "Mercado Exemplo Ltda")
        self.assertEqual(nota["cnpj"], "12.345.678/0001-90")
        self.assertEqual(nota["data"], "15/12/2026")
        self.assertEqual(nota["total"], 89.40)
        self.assertEqual(len(nota["chave"]), 44)
        # duas linhas iguais de CAFE (1001, UN) viram 1 linha com qtd=2 e total=49,00
        self.assertEqual(len(nota["itens"]), 3)
        cafe, batata, jarra = nota["itens"]
        self.assertEqual((cafe["qtd"], cafe["preco_total"], cafe["destino"]), (2, 49.0, "consumivel"))
        self.assertEqual((batata["qtd"], batata["un"], batata["preco_unit"], batata["preco_total"]), (1.25, "KG", 6.0, 7.5))
        self.assertEqual((jarra["destino"], jarra["preco_total"]), ("item", 32.9))

        # página ainda no CAPTCHA orienta o usuário
        with self.assertRaisesRegex(ValueError, "verificação da SEFAZ"):
            nfce.parse_html("<html><body><p>Marque Não sou um robô (reCAPTCHA)</p></body></html>")

    def test_parse_xml_e_bloqueio_xxe(self):
        nota = nfce.parse_conteudo(XML_EXEMPLO)
        self.assertEqual(nota["origem"], "xml")
        self.assertEqual(nota["emitente"], "Loja Exemplo")
        self.assertEqual(nota["data"], "15/12/2026")
        self.assertEqual(nota["total"], 25.50)
        self.assertEqual(len(nota["itens"]), 2)
        self.assertEqual(nota["itens"][0]["destino"], "consumivel")
        self.assertEqual(nota["itens"][1]["destino"], "item")
        with self.assertRaisesRegex(ValueError, "declarações externas"):
            nfce.parse_xml("<!DOCTYPE foo [<!ENTITY xxe SYSTEM 'file:///etc/passwd'>]><nfeProc/>")


class TestChromeCdpEServer(unittest.TestCase):
    def test_cdp_abrir_e_ler_html_e_enviar_para_inventario(self):
        cdp = _CdpFalso()
        self.addCleanup(cdp.fechar)

        class _Proc:
            def poll(self):
                return None

        c = chrome.Chrome(S.DATA_DIR, lambda *a: None, ligado=lambda: True, disponivel=True, cdp_porta=cdp.porta)
        c.proc, c.pronto = _Proc(), True

        ab = c.abrir_url("https://sat.sef.sc.gov.br/nfce/consulta?p=42261212345678000190650020000123451000123456")
        self.assertTrue(ab["ok"])
        self.assertEqual(len(cdp.abertas), 1)

        lido = c.ler_html(escolher=nfce.eh_url_nota)
        self.assertIn("MERCADO EXEMPLO LTDA", lido["html"])
        self.assertIn("sat.sef.sc.gov.br", lido["url"])

        # bloqueia CDP fora de 127.0.0.1
        with self.assertRaises(ValueError):
            chrome._cdp_comando("ws://192.168.1.50:9222/devtools/page/1", "Runtime.evaluate")

        # testa nfce_ler e nfce_enviar no servidor
        chamadas = []
        f_fake = {"id": "inventario_cadastrar_itens", "app": {"app": "inventario"}, "nome": "cadastrar_itens"}
        with mock.patch.object(S, "CHROME", c), \
             mock.patch.object(S.FERR, "achar", return_value=f_fake), \
             mock.patch.object(S.FERR, "usar", side_effect=lambda f, args, p, cl: (chamadas.append(args), ("Cadastrados.", False))[1]):
            res_ler = S.nfce_ler({})
            self.assertEqual(len(res_ler["nota"]["itens"]), 3)

            res_env = S.nfce_enviar({
                "emitente": "Mercado Exemplo",
                "data": "15/12/2026",
                "comodo": "Cozinha",
                "itens": [
                    {"nome": "Café torrado 500G", "qtd": 2, "un": "UN", "valor": 49.0, "destino": "consumivel"},
                    {"nome": "Jarra de vidro 1L", "qtd": 1, "un": "UN", "valor": 32.9, "destino": "item"},
                ],
            })
            self.assertTrue(res_env["ok"])
            self.assertEqual((res_env["consumiveis"], res_env["itens"]), (1, 1))
            self.assertEqual(chamadas[0]["comodo"], "Consumíveis")
            self.assertNotIn("valor", chamadas[0]["itens"][0])  # consumíveis não aceitam valor no InventarIA
            self.assertEqual(chamadas[1]["comodo"], "Cozinha")
            self.assertEqual(chamadas[1]["itens"][0]["valor"], 32.9)

    def test_rotas_http_nfce(self):
        cdp = _CdpFalso()
        self.addCleanup(cdp.fechar)

        class _Proc:
            def poll(self):
                return None

        c = chrome.Chrome(S.DATA_DIR, lambda *a: None, ligado=lambda: True, disponivel=True, cdp_porta=cdp.porta)
        c.proc, c.pronto = _Proc(), True

        chamadas = []
        f_cad = {"id": "inventario_cadastrar_itens", "app": {"app": "inventario"}, "nome": "cadastrar_itens"}
        f_com = {"id": "inventario_listar_comodos", "app": {"app": "inventario"}, "nome": "listar_comodos"}

        def _achar(fid):
            return {"inventario_cadastrar_itens": f_cad, "inventario_listar_comodos": f_com}.get(fid)

        def _usar(f, args, p, cl):
            if f["id"] == "inventario_listar_comodos":
                return ("Cômodos: Cozinha, Sala, Consumíveis.", False)
            chamadas.append(args)
            return ("Cadastrados.", False)

        srv = ThreadingHTTPServer(("127.0.0.1", 0), S.Tela)
        srv.daemon_threads = True
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        porta = srv.server_address[1]

        def j(metodo, caminho, corpo=None):
            h = http.client.HTTPConnection("127.0.0.1", porta, timeout=10)
            h.request(metodo, caminho, body=json.dumps(corpo).encode() if corpo is not None else None,
                      headers={"Content-Type": "application/json"})
            r = h.getresponse()
            out = (r.status, json.loads(r.read()))
            h.close()
            return out

        with mock.patch.object(S, "CHROME", c), \
             mock.patch.object(S.FERR, "achar", side_effect=_achar), \
             mock.patch.object(S.FERR, "usar", side_effect=_usar), \
             mock.patch.object(S.rondas, "_resumo_inventario", return_value={"comodos": [{"nome": "Cozinha"}, {"nome": "Sala"}], "opcoes": {"consumiveis": True}}):
            st, dest = j("GET", "/api/nfce/destinos")
            self.assertEqual(st, 200)
            self.assertTrue(dest["inventario"]["ligado"])
            self.assertIn("Cozinha", dest["inventario"]["comodos"])

            st, ab = j("POST", "/api/nfce/abrir", {"url": "42261212345678000190650020000123451000123456"})
            self.assertEqual((st, ab["aguardando"]), (200, False))
            self.assertEqual(ab["url"], "https://sat.sef.sc.gov.br/nfce/consulta")

            st, lido_chrome = j("POST", "/api/nfce/ler", {})
            self.assertEqual((st, len(lido_chrome["nota"]["itens"])), (200, 3))

            st, lido_xml = j("POST", "/api/nfce/ler", {"conteudo": XML_EXEMPLO})
            self.assertEqual((st, lido_xml["nota"]["origem"], len(lido_xml["nota"]["itens"])), (200, "xml", 2))

            st, env = j("POST", "/api/nfce/enviar", {
                "emitente": "Loja Exemplo",
                "data": "15/12/2026",
                "comodo": "Cozinha",
                "itens": [{"nome": "Detergente neutro 500ML", "qtd": 3, "un": "UN", "valor": 7.5, "destino": "consumivel"}],
            })
            self.assertEqual((st, env["ok"], env["consumiveis"]), (200, True, 1))
            self.assertEqual(len(chamadas), 1)
            self.assertEqual(chamadas[0]["comodo"], "Consumíveis")

            st, err = j("POST", "/api/nfce/abrir", {"url": "http://127.0.0.1/interno"})
            self.assertEqual(st, 400)
            self.assertIn("erro", err)

            # 1.147.0: ponte autenticada /api/central/chrome/* para o InventarIA
            h_sem = http.client.HTTPConnection("127.0.0.1", porta, timeout=10)
            h_sem.request("GET", "/api/central/chrome/estado")
            self.assertEqual(h_sem.getresponse().status, 401)
            h_sem.close()

            with mock.patch.object(S.CENTRAL, "chave_do_app", return_value="chave-inv-teste"):
                h_ok = http.client.HTTPConnection("127.0.0.1", porta, timeout=10)
                h_ok.request("GET", "/api/central/chrome/estado", headers={"X-App": "inventario", "Authorization": "Bearer chave-inv-teste"})
                r_ok = h_ok.getresponse()
                d_ok = json.loads(r_ok.read())
                h_ok.close()
                self.assertEqual((r_ok.status, d_ok["ligado"]), (200, True))

                h_ler = http.client.HTTPConnection("127.0.0.1", porta, timeout=10)
                h_ler.request("POST", "/api/central/chrome/ler", body=b"{}", headers={"X-App": "inventario", "Authorization": "Bearer chave-inv-teste", "Content-Type": "application/json"})
                r_ler = h_ler.getresponse()
                d_ler = json.loads(r_ler.read())
                h_ler.close()
                self.assertEqual(r_ler.status, 200)
                self.assertIn("MERCADO EXEMPLO LTDA", d_ler["html"])

                h_ab = http.client.HTTPConnection("127.0.0.1", porta, timeout=10)
                h_ab.request("POST", "/api/central/chrome/abrir", body=json.dumps({"url": "https://sat.sef.sc.gov.br/nfce/consulta?p=4226"}).encode(),
                             headers={"X-App": "inventario", "Authorization": "Bearer chave-inv-teste", "Content-Type": "application/json"})
                r_ab = h_ab.getresponse()
                r_ab.read()
                h_ab.close()
                self.assertEqual(r_ab.status, 200)
                self.assertIn("fullscreen", cdp.estados_janela)

                h_rs = http.client.HTTPConnection("127.0.0.1", porta, timeout=10)
                h_rs.request("POST", "/api/central/chrome/restaurar", body=b"{}",
                             headers={"X-App": "inventario", "Authorization": "Bearer chave-inv-teste", "Content-Type": "application/json"})
                r_rs = h_rs.getresponse()
                d_rs = json.loads(r_rs.read())
                h_rs.close()
                self.assertEqual((r_rs.status, d_rs["ok"], d_rs["fechadas"]), (200, True, 1))
                self.assertEqual(cdp.estados_janela[-1], "maximized")
                self.assertEqual(cdp.fechadas, ["nf1"])

                # 1.148.0: ponte autenticada /api/central/gerencia/* para o InventarIA lançar o gasto da nota
                ger_app = {"app": "gerencia", "nome": "GerencIA", "ferramentas": True, "chave": "chave-ger-teste", "url": "http://127.0.0.1:9"}
                ger_chamadas = []

                def _ger_usar(app, fn, args, pessoa, cliente, timeout=10):
                    ger_chamadas.append((fn, args))
                    if fn == "cadastros":
                        return json.dumps({
                            "contas": [
                                {"id": "k-azul", "nome": "Banco Azul", "banco": "Azul", "cartao_de_debito": True, "cartao_de_credito": {"fecha_dia": 10}, "cor": "#62B5FF"},
                                {"id": "k-din", "nome": "Carteira", "banco": "", "cartao_de_debito": True, "cor": "vermelho; x"},
                            ],
                            "categorias": [
                                {"id": "c-merc", "nome": "Supermercado", "tipo": "despesa", "cor": "#8BD45F"},
                                {"id": "c-sal", "nome": "Salário", "tipo": "receita"},
                            ],
                        })
                    return "Lançado."

                with mock.patch.object(S.APPS, "lista", return_value=[ger_app]), \
                     mock.patch.object(S.APPS, "usar", side_effect=_ger_usar):
                    h_op = http.client.HTTPConnection("127.0.0.1", porta, timeout=10)
                    h_op.request("GET", "/api/central/gerencia/opcoes", headers={"X-App": "inventario", "Authorization": "Bearer chave-inv-teste"})
                    r_op = h_op.getresponse()
                    d_op = json.loads(r_op.read())
                    h_op.close()
                    self.assertEqual((r_op.status, d_op["ligado"]), (200, True))
                    self.assertEqual(len(d_op["contas"]), 2)
                    self.assertTrue(d_op["contas"][0]["cartao"])
                    self.assertEqual([x["id"] for x in d_op["categorias"]], ["c-merc"])  # só despesas
                    # 1.151.0: a cor do banco e da categoria passa; o que não é uma cor, não
                    self.assertEqual([x.get("cor") for x in d_op["contas"]], ["#62B5FF", None])
                    self.assertEqual(d_op["categorias"][0]["cor"], "#8BD45F")

                    h_ln = http.client.HTTPConnection("127.0.0.1", porta, timeout=10)
                    h_ln.request("POST", "/api/central/gerencia/lancar",
                                 body=json.dumps({"descricao": "Mercado Central", "valor": 150.5, "data": "2026-12-15", "conta": "k-azul", "categoria": "c-merc", "cartao": True, "parcelas": 2, "obs": "Nota fiscal"}).encode(),
                                 headers={"X-App": "inventario", "Authorization": "Bearer chave-inv-teste", "Content-Type": "application/json"})
                    r_ln = h_ln.getresponse()
                    d_ln = json.loads(r_ln.read())
                    h_ln.close()
                    self.assertEqual((r_ln.status, d_ln["ok"]), (200, True))
                    self.assertEqual(ger_chamadas[-1][0], "lancar")
                    self.assertEqual(ger_chamadas[-1][1]["cartao"], True)
                    self.assertEqual(ger_chamadas[-1][1]["parcelas"], 2)

                    # 1.159.1: o total da nota vai junto só quando o GerencIA conhece o valor_total (da 1.192.0 em diante)
                    def lancar(**mais):
                        c = http.client.HTTPConnection("127.0.0.1", porta, timeout=10)
                        c.request("POST", "/api/central/gerencia/lancar",
                                  body=json.dumps({"descricao": "Mercado Central", "valor": 33.33, "conta": "k-azul", "cartao": True, **mais}).encode(),
                                  headers={"X-App": "inventario", "Authorization": "Bearer chave-inv-teste", "Content-Type": "application/json"})
                        r = c.getresponse()
                        self.assertEqual((r.status, json.loads(r.read())["ok"]), (200, True))
                        c.close()
                        return ger_chamadas[-1][1]

                    def conhece(*campos):
                        return {"instrucoes": "", "ferramentas": [{"nome": "lancar", "entrada": {"type": "object", "properties": {k: {} for k in campos}}}]}
                    with mock.patch.object(S.APPS, "ferramentas", return_value=conhece("valor", "parcelas", "valor_total")):
                        a = lancar(parcelas=3, valor_total=100)
                        self.assertEqual((a["valor"], a["parcelas"], a["parcela_atual"], a["valor_total"]), (33.33, 3, 1, 100.0))
                        self.assertNotIn("valor_total", lancar(parcelas=3), "a nota de um InventarIA de antes, sem o total")
                        self.assertNotIn("valor_total", lancar(valor_total=100), "sem parcelas, o valor já é o total")
                    with mock.patch.object(S.APPS, "ferramentas", return_value=conhece("valor", "parcelas")):
                        self.assertNotIn("valor_total", lancar(parcelas=3, valor_total=100), "um GerencIA de antes recusaria o argumento")
                    with mock.patch.object(S.APPS, "ferramentas", side_effect=apps.SemResposta("O GerencIA não respondeu.")):
                        self.assertNotIn("valor_total", lancar(parcelas=3, valor_total=100), "sem a lista das ferramentas, o de antes")
                    # 1.170.1: o GerencIA que acabou de voltar: a falta de resposta guardada não vale, pergunta de novo
                    S.APPS._falhas["gerencia"] = (S.time.time(), (ger_app["chave"], ger_app["url"]), apps.SemResposta("O GerencIA não respondeu agora."))
                    self.addCleanup(S.APPS._falhas.pop, "gerencia", None)
                    with mock.patch.object(S.APPS, "_ler_ferramentas", return_value=conhece("valor", "parcelas", "valor_total")) as leu:
                        self.assertEqual(lancar(parcelas=3, valor_total=100)["valor_total"], 100.0)
                        leu.assert_called_once()

                # 1.150.1: o GerencIA sem responder vira a resposta certa (antes, um nome errado no except dava erro 500)
                with mock.patch.object(S.APPS, "lista", return_value=[ger_app]), \
                     mock.patch.object(S.APPS, "usar", side_effect=apps.ErroApp("O GerencIA não respondeu a tempo.")):
                    h_op = http.client.HTTPConnection("127.0.0.1", porta, timeout=10)
                    h_op.request("GET", "/api/central/gerencia/opcoes", headers={"X-App": "inventario", "Authorization": "Bearer chave-inv-teste"})
                    r_op = h_op.getresponse()
                    self.assertEqual((r_op.status, json.loads(r_op.read())["ligado"]), (200, False))
                    h_op.close()
                    h_ln = http.client.HTTPConnection("127.0.0.1", porta, timeout=10)
                    h_ln.request("POST", "/api/central/gerencia/lancar",
                                 body=json.dumps({"descricao": "Mercado Central", "valor": 10, "data": "2026-12-15", "conta": "k-azul", "categoria": "c-merc"}).encode(),
                                 headers={"X-App": "inventario", "Authorization": "Bearer chave-inv-teste", "Content-Type": "application/json"})
                    r_ln = h_ln.getresponse()
                    self.assertEqual((r_ln.status, json.loads(r_ln.read())["erro"]), (400, "O GerencIA não respondeu a tempo."))
                    h_ln.close()

    def test_ler_html_prefere_e_abre_nfce_detalhada(self):
        html_resumo = HTML_EXEMPLO + '<a id="Body_conFooter_btnVerDetalhe">Ver NFC-e detalhada</a>'
        html_det = '<html><body><div id="Prod"><table class="toggle box"><tr><td class="fixo-prod-serv-descricao"><span>CAFE</span></td></tr></table></div></body></html>'

        class _Proc:
            def poll(self):
                return None

        # 1) Quando a aba detalhada já está aberta junto da resumida, escolhe a detalhada direto sem clicar de novo
        cdp1 = _CdpFalso(
            html=html_resumo,
            url="https://sat.sef.sc.gov.br/tax.NET/Sat.NFe.Web/NFCe/NFCe_Detalhes.aspx?rq=1",
            html_detalhe=html_det,
            detalhe_aberta=True,
        )
        self.addCleanup(cdp1.fechar)
        c1 = chrome.Chrome(S.DATA_DIR, lambda *a: None, ligado=lambda: True, disponivel=True, cdp_porta=cdp1.porta)
        c1.proc, c1.pronto = _Proc(), True
        lido1 = c1.ler_html(url_preferida="https://sat.sef.sc.gov.br/nfce/consulta?p=4226", escolher=nfce.eh_url_nota, espera_detalhe=0.4, passo_detalhe=0.05)
        self.assertIn("Nfe_DetalheCert.aspx", lido1["url"])
        self.assertIn('id="Prod"', lido1["html"])
        self.assertEqual(cdp1.cliques_detalhe, 0)

        # 2) Quando só a resumida (já aberta pós-validação) está na tela, clica em Ver NFC-e detalhada e lê a nova aba
        cdp2 = _CdpFalso(
            html=html_resumo,
            url="https://sat.sef.sc.gov.br/tax.NET/Sat.NFe.Web/NFCe/NFCe_Detalhes.aspx?rq=1",
            html_detalhe=html_det,
            detalhe_aberta=False,
        )
        self.addCleanup(cdp2.fechar)
        c2 = chrome.Chrome(S.DATA_DIR, lambda *a: None, ligado=lambda: True, disponivel=True, cdp_porta=cdp2.porta)
        c2.proc, c2.pronto = _Proc(), True
        lido2 = c2.ler_html(url_preferida="https://sat.sef.sc.gov.br/nfce/consulta?p=4226", escolher=nfce.eh_url_nota, espera_detalhe=0.6, passo_detalhe=0.05)
        self.assertEqual(cdp2.cliques_detalhe, 1)
        self.assertIn("Nfe_DetalheCert.aspx", lido2["url"])
        self.assertIn('id="Prod"', lido2["html"])

        # 3) Se a nova aba não abrir, faz fallback seguro para o HTML resumido sem perder a nota
        cdp3 = _CdpFalso(
            html=html_resumo,
            url="https://sat.sef.sc.gov.br/tax.NET/Sat.NFe.Web/NFCe/NFCe_Detalhes.aspx?rq=1",
            html_detalhe="",
            detalhe_aberta=False,
        )
        self.addCleanup(cdp3.fechar)
        c3 = chrome.Chrome(S.DATA_DIR, lambda *a: None, ligado=lambda: True, disponivel=True, cdp_porta=cdp3.porta)
        c3.proc, c3.pronto = _Proc(), True
        lido3 = c3.ler_html(url_preferida="https://sat.sef.sc.gov.br/nfce/consulta?p=4226", escolher=nfce.eh_url_nota, espera_detalhe=0.25, passo_detalhe=0.05)
        self.assertIn("MERCADO EXEMPLO LTDA", lido3["html"])


if __name__ == "__main__":
    unittest.main()
