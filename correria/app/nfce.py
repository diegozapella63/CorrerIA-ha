"""1.145.0: leitura de cupom fiscal (NFC-e e NF-e) a partir do HTML aberto pelo usuário no Chrome virtual ou de arquivo
XML/HTML, sem dependências externas (só biblioteca padrão).

Não burla CAPTCHA nem faz scraping em massa: o usuário abre a página da SEFAZ no Chrome virtual, resolve qualquer
verificação manualmente e aciona a leitura da página já exibida na tela.
"""
from html.parser import HTMLParser
import ipaddress
import re
import urllib.parse
import xml.etree.ElementTree as ET

# Portais públicos de consulta NFC-e por código UF (dois primeiros dígitos da chave de acesso de 44 dígitos)
PORTAIS_UF = {
    "12": "https://www.sefaznet.ac.gov.br/nfce/consulta",
    "27": "https://nfce.sefaz.al.gov.br/portalNFCE/",
    "13": "https://sistemas.sefaz.am.gov.br/nfceweb/formConsulta.do",
    "29": "https://nfe.sefaz.ba.gov.br/servicos/nfce/default.aspx",
    "23": "https://nfce.sefaz.ce.gov.br/pages/consultaNota.jsf",
    "53": "https://dec.fazenda.df.gov.br/nfce/",
    "32": "https://app.sefaz.es.gov.br/ConsultaNFCe/",
    "52": "https://nfeweb.sefaz.go.gov.br/nfeweb/sites/nfce/danfeNFCe",
    "21": "https://www.nfce.sefaz.ma.gov.br/portal/consultarnfce.jsp",
    "51": "https://www.sefaz.mt.gov.br/nfce/consultanfce",
    "50": "https://www.dfe.ms.gov.br/nfce/consulta/",
    "31": "https://portalsped.fazenda.mg.gov.br/portalnfce",
    "15": "https://appnfc.sefa.pa.gov.br/portal/view/consultas/nfce/consultanfce.seam",
    "25": "https://www.sefaz.pb.gov.br/nfce",
    "41": "https://www.fazenda.pr.gov.br/nfce/consulta",
    "26": "https://nfce.sefaz.pe.gov.br/nfce/consulta",
    "22": "https://www.sefaz.pi.gov.br/nfce/consulta",
    "33": "https://consultadfe.fazenda.rj.gov.br/consultaNFCe/paginas/consultaQRCode.faces",
    "24": "https://nfce.set.rn.gov.br/consultarNFCe.aspx",
    "43": "https://www.sefaz.rs.gov.br/NFCE/NFCE-COM.aspx",
    "11": "https://www.nfce.sefin.ro.gov.br/consultanfce/consulta.jsp",
    "14": "https://www.sefaz.rr.gov.br/nfce/servlet/wp_consulta_nfce",
    "42": "https://sat.sef.sc.gov.br/nfce/consulta",
    "35": "https://www.nfce.fazenda.sp.gov.br/NFCeConsultaPublica/Paginas/ConsultaPublica.aspx",
    "28": "https://www.nfce.se.gov.br/portal/portalNoticias.jsp",
    "17": "https://www.sefaz.to.gov.br/nfce/consulta",
}
PORTAL_NFE_NACIONAL = "https://www.nfe.fazenda.gov.br/portal/consultaRecaptcha.aspx"

# Palavras comuns de itens duráveis (sugere destino "item"; o restante sugere "consumivel")
PALAVRAS_ITEM = (
    "pano copa", "pano de prato", "jarra", "pote", "potes", "conj.potes", "conjunto de potes",
    "panela", "frigideira", "copo", "copos", "taca", "taça", "prato", "talher", "garfo", "faca",
    "colher", "toalha", "travesseiro", "lencol", "lençol", "cobertor", "edredom", "lampada", "lâmpada",
    "cabo ", "adaptador", "carregador", "extensao", "extensão", "regua", "régua", "tomada", "fone ",
    "ferramenta", "chave de fenda", "martelo", "alicate", "balde", "vassoura", "rodo", "cabide",
    "organizador", "caixa plast", "lixeira", "escorredor", "forma ", "assadeira", "garrafa term",
    "garrafa térm", "mop ", "tapete", "cortina", "vaso ", "tesoura", "pilha recarreg",
)

SIGLAS_CURTAS = {"KG", "G", "MG", "ML", "L", "UN", "CX", "PC", "PCT", "LT", "GF", "LED", "USB", "HDMI", "UV", "TV", "HD", "SSD", "PET", "BOV", "FGO", "SC", "RS", "PR", "SP", "RJ", "MG"}
PREPOSICOES = {"de", "da", "do", "das", "dos", "e", "em", "com", "sem", "para", "por", "a", "ao", "na", "no"}
UNIDADES_DISCRETAS = {"UN", "UND", "UNID", "CX", "PC", "PÇ", "PCT", "FR", "LT", "GF", "FD", "DZ", "PT", "EMB", "BD", "SC"}
CHAVE_RE = re.compile(r"\b(\d{44})\b")
URL_NOTA_RE = re.compile(r"(nfce|nfe|sefaz|sef\.|fazenda\.|sat\.sef|svrs|dfe\.|sefin|sefa\.|danfe)", re.I)


def eh_url_nota(url):
    """Diz se um endereço parece ser de portal de consulta de NFC-e ou NF-e."""
    u = str(url or "").strip()
    return bool(u.startswith(("http://", "https://")) and URL_NOTA_RE.search(u))


def _url_segura(url):
    p = urllib.parse.urlparse(url)
    if p.scheme not in ("http", "https") or not p.hostname:
        raise ValueError("Endereço inválido. Cole um link http:// ou https:// da nota fiscal.")
    host = p.hostname.lower().strip("[]")
    if host in ("localhost", "127.0.0.1", "::1", "0.0.0.0") or host.endswith((".local", ".internal")):
        raise ValueError("Endereço local não é aceito.")
    try:
        ip = ipaddress.ip_address(host)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
            raise ValueError("Endereço de rede interna não é aceito.")
    except ValueError as e:
        if "rede interna" in str(e):
            raise
    return url


def normalizar_destino(texto):
    """Recebe o texto do QR Code (link da SEFAZ) ou a chave de acesso de 44 dígitos e devolve {url, chave}."""
    t = " ".join(str(texto or "").split())
    if not t:
        raise ValueError("Cole o link do QR Code ou a chave de 44 dígitos da nota.")
    if re.match(r"^https?://", t, re.I):
        url = _url_segura(t)
        m = re.search(r"(\d{44})", url)
        return {"url": url, "chave": m.group(1) if m else ""}
    dig = re.sub(r"\D", "", t)
    if len(dig) == 44:
        uf, modelo = dig[:2], dig[20:22]
        if modelo == "55":
            return {"url": PORTAL_NFE_NACIONAL, "chave": dig}
        base = PORTAIS_UF.get(uf, PORTAL_NFE_NACIONAL)
        return {"url": base, "chave": dig}
    raise ValueError("Cole o link completo do QR Code (https://…) ou os 44 dígitos da chave de acesso.")


def _num_br(txt):
    s = re.sub(r"[^\d.,-]", "", str(txt or ""))
    if not s:
        return None
    if "," in s:
        s = s.replace(".", "").replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def limpar_nome(nome):
    """Transforma nomes em CAIXA ALTA de cupom fiscal em texto legível, preservando siglas e medidas."""
    t = " ".join(str(nome or "").split())
    if not t:
        return ""
    letras = [c for c in t if c.isalpha()]
    if not letras or sum(1 for c in letras if c.isupper()) / len(letras) < 0.75:
        return t[:140]
    palavras = t.split(" ")
    out = []
    for i, w in enumerate(palavras):
        limpa = re.sub(r"[^A-Za-zÀ-ÿ0-9]", "", w)
        up = limpa.upper()
        if up in SIGLAS_CURTAS or re.match(r"^\d+[A-Z]{1,3}$", up):
            out.append(w.upper())
        elif i > 0 and w.lower() in PREPOSICOES:
            out.append(w.lower())
        else:
            out.append(w.capitalize())
    return " ".join(out)[:140]


def sugerir_destino(nome):
    """Sugere 'item' para objetos duráveis e 'consumivel' para alimentos, limpeza e higiene."""
    s = " " + str(nome or "").lower() + " "
    for kw in PALAVRAS_ITEM:
        if kw in s:
            return "item"
    return "consumivel"


def _formatar_chave(ch):
    dig = re.sub(r"\D", "", str(ch or ""))
    return dig if len(dig) == 44 else ""


def _agrupar_itens(itens):
    """Agrupa linhas idênticas com mesmo código, unidade discreta e preço unitário (ex.: duas linhas de 1 UN do mesmo item)."""
    agrupados = []
    por_chave = {}
    for it in itens:
        cod = str(it.get("codigo") or "").strip()
        un = str(it.get("un") or "UN").upper().strip() or "UN"
        pu = round(float(it.get("preco_unit") or 0), 4)
        chave = (cod, str(it.get("nome_original") or "").upper(), un, pu) if cod and un in UNIDADES_DISCRETAS else None
        if chave and chave in por_chave:
            dest = por_chave[chave]
            dest["qtd"] = round(dest["qtd"] + float(it["qtd"]), 3)
            dest["preco_total"] = round(dest["preco_total"] + float(it["preco_total"]), 2)
        else:
            copia = dict(it)
            agrupados.append(copia)
            if chave:
                por_chave[chave] = copia
    return agrupados


def _finalizar_item(nome_orig, codigo="", ean="", qtd=1.0, un="UN", preco_unit=0.0, preco_total=0.0):
    orig = " ".join(str(nome_orig or "").split())
    if not orig:
        return None
    q = round(float(qtd), 3) if qtd and qtd > 0 else 1.0
    if q == int(q):
        q = int(q)
    pu = round(float(preco_unit or 0), 2)
    pt = round(float(preco_total or 0), 2)
    if not pt and pu:
        pt = round(pu * float(q), 2)
    if not pu and pt and q:
        pu = round(pt / float(q), 2)
    nome = limpar_nome(orig)
    return {
        "nome": nome,
        "nome_original": orig[:160],
        "codigo": str(codigo or "").strip()[:40],
        "ean": str(ean or "").strip()[:20],
        "qtd": q,
        "un": (str(un or "UN").strip().upper() or "UN")[:10],
        "preco_unit": pu,
        "preco_total": pt,
        "destino": sugerir_destino(orig),
    }


def parse_xml(conteudo):
    """Lê um XML oficial de NF-e ou NFC-e (nfeProc / NFe / infNFe)."""
    txt = str(conteudo or "").strip()
    if "<!DOCTYPE" in txt.upper() or "<!ENTITY" in txt.upper():
        raise ValueError("XML com declarações externas não é aceito.")
    try:
        raiz = ET.fromstring(txt)
    except ET.ParseError as e:
        raise ValueError(f"XML inválido: {e}") from None

    def tag(el):
        return el.tag.rsplit("}", 1)[-1] if isinstance(el.tag, str) else ""

    def achar(el, caminho):
        atual = el
        for parte in caminho.split("/"):
            if atual is None:
                return None
            atual = next((c for c in atual if tag(c) == parte), None)
        return atual

    def txt_de(el, caminho):
        n = achar(el, caminho)
        return " ".join((n.text or "").split()) if n is not None and n.text else ""

    inf = next((el for el in raiz.iter() if tag(el) == "infNFe"), None)
    if inf is None:
        raise ValueError("Este XML não parece ser uma NF-e ou NFC-e.")

    chave = _formatar_chave(str(inf.attrib.get("Id") or "").removeprefix("NFe"))
    emit = achar(inf, "emit")
    ide = achar(inf, "ide")
    tot = achar(inf, "total/ICMSTot")
    emitente = txt_de(emit, "xFant") or txt_de(emit, "xNome")
    cnpj = txt_de(emit, "CNPJ")
    if len(cnpj) == 14:
        cnpj = f"{cnpj[:2]}.{cnpj[2:5]}.{cnpj[5:8]}/{cnpj[8:12]}-{cnpj[12:]}"
    dh = txt_de(ide, "dhEmi") or txt_de(ide, "dEmi")
    data_br = f"{dh[8:10]}/{dh[5:7]}/{dh[:4]}" if re.match(r"^\d{4}-\d{2}-\d{2}", dh) else dh[:10]
    numero = txt_de(ide, "nNF")
    serie = txt_de(ide, "serie")
    total = _num_br(txt_de(tot, "vNF")) or 0.0

    itens = []
    for det in (c for c in inf if tag(c) == "det"):
        prod = achar(det, "prod")
        if prod is None:
            continue
        ean = txt_de(prod, "cEAN")
        if ean.upper() == "SEM GTIN":
            ean = ""
        item = _finalizar_item(
            txt_de(prod, "xProd"),
            codigo=txt_de(prod, "cProd"),
            ean=ean,
            qtd=_num_br(txt_de(prod, "qCom")) or 1.0,
            un=txt_de(prod, "uCom") or "UN",
            preco_unit=_num_br(txt_de(prod, "vUnCom")) or 0.0,
            preco_total=_num_br(txt_de(prod, "vProd")) or 0.0,
        )
        if item:
            itens.append(item)
    if not itens:
        raise ValueError("Nenhum item encontrado no XML da nota.")
    itens = _agrupar_itens(itens)
    if not total:
        total = round(sum(i["preco_total"] for i in itens), 2)
    return {
        "origem": "xml",
        "emitente": limpar_nome(emitente) or "Estabelecimento",
        "cnpj": cnpj,
        "data": data_br,
        "numero": numero,
        "serie": serie,
        "chave": chave,
        "total": round(total, 2),
        "qtd_linhas": len(itens),
        "itens": itens,
    }


class _ParserDanfeHtml(HTMLParser):
    """Extrai estabelecimento, tabela de itens (#tabResult / tr[id^=Item]), totais e chave do HTML da DANFE NFC-e."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.emitente = ""
        self.chave = ""
        self.total = None
        self.itens = []
        self.texto_tudo = []
        self._em_script = False
        self._pilha = []
        self._em_tabela = False
        self._tab_prof = 0
        self._tr_atual = None
        self._span_alvo = None
        self._buf = []

    def _tem_classe(self, attrs, *nomes):
        cls = set((attrs.get("class") or "").split())
        return any(n in cls for n in nomes)

    def handle_starttag(self, tag, attrs_list):
        attrs = dict(attrs_list)
        t = tag.lower()
        if t in ("script", "style"):
            self._em_script = True
            return
        self._pilha.append(t)
        aid = attrs.get("id") or ""
        if t == "table" and (aid in ("tabResult", "myTable") or "tabResult" in aid):
            self._em_tabela = True
            self._tab_prof = len(self._pilha)
        elif t == "tr" and (self._em_tabela or aid.lower().startswith("item")):
            self._tr_atual = {"nome": "", "cod": "", "qtd": "", "un": "", "unit": "", "valor": ""}
        elif self._tr_atual is not None and t in ("span", "td"):
            if self._tem_classe(attrs, "txtTit", "txtTit2") and not self._tr_atual["nome"]:
                self._span_alvo, self._buf = "nome", []
            elif self._tem_classe(attrs, "RCod"):
                self._span_alvo, self._buf = "cod", []
            elif self._tem_classe(attrs, "Rqtd"):
                self._span_alvo, self._buf = "qtd", []
            elif self._tem_classe(attrs, "RUN"):
                self._span_alvo, self._buf = "un", []
            elif self._tem_classe(attrs, "RvlUnit"):
                self._span_alvo, self._buf = "unit", []
            elif self._tem_classe(attrs, "valor"):
                self._span_alvo, self._buf = "valor", []
        elif not self.emitente and (aid == "u20" or self._tem_classe(attrs, "txtTopo")):
            self._span_alvo, self._buf = "emitente", []
        elif not self.chave and self._tem_classe(attrs, "chave"):
            self._span_alvo, self._buf = "chave", []
        elif self.total is None and self._tem_classe(attrs, "txtMax"):
            self._span_alvo, self._buf = "total", []

    def handle_endtag(self, tag):
        t = tag.lower()
        if t in ("script", "style"):
            self._em_script = False
            return
        if self._span_alvo and t in ("span", "div", "td"):
            val = " ".join("".join(self._buf).split())
            if self._span_alvo == "emitente" and val:
                self.emitente = val
            elif self._span_alvo == "chave" and val:
                self.chave = _formatar_chave(val) or self.chave
            elif self._span_alvo == "total" and val:
                self.total = _num_br(val)
            elif self._tr_atual is not None and self._span_alvo in self._tr_atual and val:
                self._tr_atual[self._span_alvo] = val
            self._span_alvo, self._buf = None, []
        if t == "tr" and self._tr_atual is not None:
            r = self._tr_atual
            if r["nome"]:
                self.itens.append(r)
            self._tr_atual = None
        if self._em_tabela and len(self._pilha) == self._tab_prof and t == "table":
            self._em_tabela = False
        if self._pilha:
            self._pilha.pop()

    def handle_data(self, data):
        if self._em_script:
            return
        if self._span_alvo:
            self._buf.append(data)
        if data.strip():
            self.texto_tudo.append(data.strip())


def parse_html(html, url=""):
    """Lê o HTML renderizado de uma página pública de NFC-e (padrão nacional XSLT 2.07 — SC, RS, PR, SP, RJ, MG, SVRS…)."""
    bruto = str(html or "")
    if not bruto.strip():
        raise ValueError("A página aberta está vazia.")
    p = _ParserDanfeHtml()
    p.feed(bruto)
    texto = " ".join(p.texto_tudo)

    itens = []
    for r in p.itens:
        m_cod = re.search(r"(\d+)", r["cod"])
        m_qtd = re.search(r"(\d[\d.,]*)", r["qtd"])
        un = re.sub(r"^UN\s*:\s*", "", r["un"], flags=re.I).strip() or "UN"
        m_unit = re.search(r"(\d[\d.,]*)", r["unit"])
        m_val = re.search(r"(\d[\d.,]*)", r["valor"])
        item = _finalizar_item(
            r["nome"],
            codigo=m_cod.group(1) if m_cod else "",
            qtd=_num_br(m_qtd.group(1)) if m_qtd else 1.0,
            un=un,
            preco_unit=_num_br(m_unit.group(1)) if m_unit else 0.0,
            preco_total=_num_br(m_val.group(1)) if m_val else 0.0,
        )
        if item:
            itens.append(item)

    if not itens:
        baixo = texto.lower()
        if any(k in baixo for k in ("captcha", "não sou um robô", "nao sou um robo", "recaptcha", "hcaptcha", "verificação", "digite o código")):
            raise ValueError("A página ainda está na verificação da SEFAZ. Resolva no Chrome virtual, espere os itens aparecerem e toque em Ler cupom aberto.")
        raise ValueError("Não encontrei os itens da nota na aba aberta. Abra a consulta da NFC-e no Chrome virtual e espere a lista de itens aparecer.")

    itens = _agrupar_itens(itens)
    m_cnpj = re.search(r"CNPJ\s*:\s*([\d./-]+)", texto, re.I)
    m_data = re.search(r"Emiss[ãa]o\s*:\s*(\d{2}/\d{2}/\d{4})", texto, re.I)
    m_num = re.search(r"N[úu]mero\s*:\s*(\d+)", texto, re.I)
    m_ser = re.search(r"S[ée]rie\s*:\s*(\d+)", texto, re.I)
    chave = p.chave
    if not chave:
        m_ch = re.search(r"(\d{4}(?:\s*\d{4}){10})", texto) or re.search(r"(\d{44})", str(url or ""))
        if m_ch:
            chave = _formatar_chave(m_ch.group(1))
    total = p.total if p.total is not None else round(sum(i["preco_total"] for i in itens), 2)
    return {
        "origem": "html",
        "emitente": limpar_nome(p.emitente) or "Estabelecimento",
        "cnpj": m_cnpj.group(1) if m_cnpj else "",
        "data": m_data.group(1) if m_data else "",
        "numero": m_num.group(1) if m_num else "",
        "serie": m_ser.group(1) if m_ser else "",
        "chave": chave,
        "total": round(float(total), 2),
        "qtd_linhas": len(itens),
        "itens": itens,
    }


def parse_conteudo(conteudo, url=""):
    """Detecta automaticamente se o conteúdo é XML ou HTML de NFC-e/NF-e e extrai os dados."""
    txt = str(conteudo or "").lstrip("\ufeff \t\r\n")
    if not txt:
        raise ValueError("Nenhum conteúdo recebido da nota.")
    inicio = txt[:600].lower()
    if "<nfeproc" in inicio or "<infnfe" in inicio or (inicio.startswith("<?xml") and "<nfe" in inicio):
        return parse_xml(txt)
    return parse_html(txt, url=url)
