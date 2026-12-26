"""Os Dados do CorrerIA (Configurações › Dados): exportar, o backup na pasta share, importar, as versões anteriores e o
Começar do zero. Um arquivo .zip com os arquivos de /data e um `correria.json` dizendo de que app e de que versão é.

1.29.0 (o dono: "não tem o backup no correria, igual nos outros apps", "pode colocar os segredos e conversas no backup"):
o arquivo leva TUDO, o token da Meta, a chave secreta e as conversas inclusive. Por isso fica com a permissão só do dono
e a tela avisa para guardar como uma senha. Só biblioteca padrão."""
import io
import json
import os
import re
import secrets
import time
import zipfile
import zlib

# o que entra, nesta ordem; o que não existe ainda fica de fora
# (o lembrancas.json é de um backup de antes da 1.31.0: ao voltar, o servidor leva as frases para a memória de todos os apps)
ARQUIVOS = ("config.json", "conversas.json", "mcp.json", "rondas.json", "rondas_minhas.json", "ronda_pulos.json", "lembrancas.json", "uso_ia.json", "youtube.json", "custo_ia.json", "planilhas.json", "emails_gov.json")
# o que o Começar do zero apaga: as conversas, as rondas (o histórico, as criadas ou mudadas e, 1.167.0, as puladas), o Uso da IA e,
# 1.169.0, as escolhas das planilhas do Google (o login sai junto, pelo servidor; ele nunca entra no arquivo) e, 1.170.0, as dos
# e-mails do governo (o que chegou também sai junto, e também nunca entra no arquivo).
# Ficam as configurações (o WhatsApp, o endereço, os números, a aparência) e as IAs conectadas. A Memória da IA não é
# daqui (1.31.0: é de todos os apps, na pasta share): não entra no arquivo nem é apagada.
DO_ZERO = ("conversas.json", "rondas.json", "rondas_minhas.json", "ronda_pulos.json", "uso_ia.json", "planilhas.json", "emails_gov.json")
MANIFESTO = "correria.json"
MAX_ZIP = 30 * 1024 * 1024       # o arquivo que chega
MAX_ARQUIVO = 25 * 1024 * 1024   # cada arquivo dentro dele, aberto
# 1.138.2: os erros do Importar iguais nos 8 apps (o dono: «sim, pode seguir»; _revisao/textos-familia.md)
NAO_E = "Este arquivo não é um backup do CorrerIA. Escolha o arquivo de um Exportar ou de um backup."
INCOMPLETO = "O arquivo está incompleto ou não é um backup. Baixe de novo e tente outra vez."
MAX_BACKUPS, MAX_VERSOES = 10, 3
NOME_RE = re.compile(r"^correria-(\d{4}-\d{2}-\d{2})-(\d{6})(?:-([a-z]+))?\.zip$")
MOTIVOS = {"importar": "antes de importar", "restaurar": "antes de restaurar", "zero": "antes de começar do zero"}


class ErroDados(ValueError):
    """O que dizer à pessoa."""


def montar_zip(data_dir, versao, agora_iso, fora=()):
    """O .zip com os arquivos que existem em data_dir (menos os de `fora`: os que não abriram). Devolve os bytes."""
    saida = io.BytesIO()
    dentro = []
    with zipfile.ZipFile(saida, "w", zipfile.ZIP_DEFLATED) as z:
        for nome in (n for n in ARQUIVOS if n not in fora):
            try:
                with open(os.path.join(data_dir, nome), "rb") as f:
                    z.writestr(nome, f.read())
                dentro.append(nome)
            except OSError:
                pass
        z.writestr(MANIFESTO, json.dumps({"app": "correria", "nome": "CorrerIA", "versao": versao, "gravado_em": agora_iso, "arquivos": dentro},
                                         ensure_ascii=False))
    return saida.getvalue()


def _do_zip(z, nome):
    """O texto de um arquivo do .zip, com o tamanho conferido antes de ler: um .zip de poucos KB pode abrir em GB."""
    if z.getinfo(nome).file_size > MAX_ARQUIVO:
        raise ErroDados(f"Um arquivo do backup passa de {MAX_ARQUIVO // 1048576} MB, o máximo para importar.")
    return z.read(nome).decode("utf-8")


def ler_zip(dados):
    """Confere um .zip do CorrerIA e devolve ({arquivo: texto}, manifesto). ErroDados diz o que há de errado."""
    if not dados or len(dados) > MAX_ZIP:
        raise ErroDados(f"O arquivo passa de {MAX_ZIP // 1048576} MB, o máximo para importar." if dados else "Escolha o arquivo do backup.")
    try:
        z = zipfile.ZipFile(io.BytesIO(dados))
        nomes = z.namelist()
        if MANIFESTO not in nomes:
            raise ErroDados(NAO_E)
        man = json.loads(_do_zip(z, MANIFESTO))
        if not isinstance(man, dict) or man.get("app") != "correria":
            raise ErroDados(NAO_E)
        arquivos = {}
        for nome in ARQUIVOS:
            if nome not in nomes:
                continue
            texto = _do_zip(z, nome)
            if not isinstance(json.loads(texto), dict):
                raise ErroDados("O arquivo está danificado. Exporte de novo e tente outra vez.")
            arquivos[nome] = texto
    except ErroDados:
        raise
    except (zipfile.BadZipFile, zlib.error, ValueError, KeyError, OSError, UnicodeDecodeError):
        raise ErroDados(INCOMPLETO) from None
    if "config.json" not in arquivos:
        raise ErroDados(INCOMPLETO)
    return arquivos, man


def um_arquivo(dados, nome):
    """1.158.0: o texto de um arquivo só de um .zip do CorrerIA, para trazer de volta o que estragou; None quando ele não está
    no .zip ou também não abre."""
    try:
        with zipfile.ZipFile(io.BytesIO(dados)) as z:
            if z.getinfo(nome).file_size > MAX_ARQUIVO:
                return None
            texto = z.read(nome).decode("utf-8")
        return texto if isinstance(json.loads(texto), dict) else None
    except (zipfile.BadZipFile, zlib.error, ValueError, KeyError, OSError):
        return None


def aplicar(data_dir, arquivos, gravar, ficam=()):
    """Troca os dados pelos do backup: grava os que vieram e tira os que o backup não tem. ficam: os que continuam como estão."""
    for nome in (n for n in ARQUIVOS if n not in ficam):
        caminho = os.path.join(data_dir, nome)
        if nome in arquivos:
            gravar(caminho, arquivos[nome])
        else:
            _tirar(caminho)


def zerar(data_dir):
    for nome in DO_ZERO:
        _tirar(os.path.join(data_dir, nome))


def _tirar(caminho):
    try:
        os.remove(caminho)
    except OSError:
        pass


def nome_do_arquivo(agora=None, motivo=""):
    t = time.localtime(agora if agora is not None else time.time())
    return f"correria-{time.strftime('%Y-%m-%d-%H%M%S', t)}{'-' + motivo if motivo else ''}.zip"


def guardar(pasta, dados, maximo, agora=None, motivo=""):
    """Grava um .zip em pasta (só do dono) e fica com os `maximo` mais novos do mesmo jeito: os automáticos (sem motivo) e os
    de antes de uma mudança (com motivo) contam à parte, e uma cópia automática nunca tira a de antes. Devolve o nome."""
    os.makedirs(pasta, exist_ok=True)
    nome = nome_do_arquivo(agora, motivo)
    caminho = os.path.join(pasta, nome)
    tmp = f"{caminho}.{os.getpid()}.{secrets.token_hex(4)}.tmp"  # a revisão: dois ao mesmo tempo não gravam no mesmo .tmp
    with open(tmp, "wb") as f:
        f.write(dados)
        f.flush()
        os.fsync(f.fileno())
    os.chmod(tmp, 0o600)
    os.replace(tmp, caminho)
    de_antes = bool(motivo)
    for velho in [x["nome"] for x in listar(pasta) if bool(NOME_RE.match(x["nome"]).group(3)) == de_antes][maximo:]:
        _tirar(os.path.join(pasta, velho))
    return nome


def listar(pasta):
    """Os .zip de pasta, do mais novo para o mais velho: [{nome, em (AAAA-MM-DDTHH:MM:SS), tamanho, motivo}]."""
    try:
        nomes = os.listdir(pasta)
    except OSError:
        return []
    out = []
    for n in nomes:
        m = NOME_RE.match(n)
        if not m:
            continue
        h = m.group(2)
        try:
            st = os.stat(os.path.join(pasta, n))
        except OSError:
            continue
        out.append({"nome": n, "em": f"{m.group(1)}T{h[:2]}:{h[2:4]}:{h[4:]}", "tamanho": st.st_size, "motivo": MOTIVOS.get(m.group(3) or "", ""),
                    "_ordem": (m.group(1), h, st.st_mtime_ns)})  # dois no mesmo segundo: o gravado por último é o mais novo
    out.sort(key=lambda x: x.pop("_ordem"), reverse=True)
    return out


def abrir(pasta, nome):
    """Os bytes de um .zip de pasta, pelo nome (só os nomes que o app mesmo dá)."""
    if not NOME_RE.match(str(nome or "")):
        raise ErroDados("Não achei esse backup.")
    try:
        with open(os.path.join(pasta, nome), "rb") as f:
            return f.read()
    except OSError:
        raise ErroDados("Não achei esse backup.") from None
