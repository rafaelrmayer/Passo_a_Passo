import csv
import hashlib
import time
from base64 import b64encode
from threading import Lock
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from pydantic import BaseModel, PositiveInt

BASE = Path(__file__).parent
CATEGORIES = dict(saude="Saúde", educacao="Educação", cotidiano="Cotidiano",
                  transporte="Transporte", social="Convívio social",
                  trabalho="Trabalho", imprevistos="Imprevistos")
NOTICE = "Cada lugar funciona de um jeito. A ordem pode mudar. Você pode pedir ajuda ou uma pausa."


class Categoria(BaseModel):
    id: str
    nome: str
    quantidade: PositiveInt


class Resumo(BaseModel):
    id: str
    titulo: str
    categoria: str


class Situacao(Resumo):
    aviso: str = NOTICE
    etapas: list[str]
    estimulos: str
    mudanca: str
    apoio: str
    fim: str


def catalogo():
    dados = {}
    with (BASE / "situacoes.csv").open(encoding="utf-8", newline="") as arquivo:
        for row in csv.DictReader(arquivo, delimiter="|"):
            if (row["id"] in dados or row["categoria"] not in CATEGORIES
                    or None in row or not all(v and v.strip() for v in row.values())):
                raise ValueError("Verifique a situação " + row["id"])
            etapas = [row.pop("primeiro"), row.pop("depois")]
            dados[row["id"]] = Situacao(**row, etapas=etapas)
    return dados


dados = catalogo()
app = FastAPI(title="Passo a Passo API", version="0.1.0", description=NOTICE + "\n\nDesenvolvida por Rafael Ricardo Mayer.",
              redoc_url=None, docs_url=None)


class Limite:
    """Orçamento global por processo, sem identificar visitantes."""

    def __init__(self, taxa=60, capacidade=120):
        self.taxa = taxa
        self.capacidade = capacidade
        self.saldo = capacidade
        self.atualizado = time.monotonic()
        self.lock = Lock()

    def permitir(self):
        with self.lock:
            agora = time.monotonic()
            self.saldo = min(self.capacidade, self.saldo + (agora - self.atualizado) * self.taxa)
            self.atualizado = agora
            if self.saldo < 1:
                return False
            self.saldo -= 1
            return True


limite = Limite()


@app.middleware("http")
async def cabecalhos(request, call_next):
    if limite.permitir():
        response = await call_next(request)
    else:
        response = JSONResponse({"detail": "Tente novamente em instantes."}, 429,
                                headers={"Retry-After": "1"})
    response.headers["Content-Security-Policy"] = POLITICAS.get(request.url.path, PADRAO)
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    return response


@app.get("/v1/categorias")
def categorias() -> list[Categoria]:
    return [Categoria(id=k, nome=v, quantidade=sum(s.categoria == k for s in dados.values()))
            for k, v in CATEGORIES.items()]


@app.get("/v1/situacoes", response_model=list[Resumo], responses={404: {"description": "Categoria desconhecida"}})
def listar_situacoes(categoria: str | None = None):
    if categoria is not None and categoria not in CATEGORIES:
        raise HTTPException(404, "Categoria não encontrada.")
    return [s for s in dados.values() if categoria is None or s.categoria == categoria]


@app.get("/v1/situacoes/{identificador}", responses={404: {"description": "Situação desconhecida"}})
def consultar_situacao(identificador: str) -> Situacao:
    if identificador not in dados:
        raise HTTPException(404, "Situação não encontrada.")
    return dados[identificador]


def gerar_guia():
    import json
    payload = json.dumps([CATEGORIES, [s.model_dump() for s in dados.values()]],
                         ensure_ascii=False).replace("<", r"\u003c")
    return (BASE / "pagina.html").read_text(encoding="utf-8").replace("/*DADOS*/", payload)


GUIA = gerar_guia()
SWAGGER = BASE / "node_modules" / "swagger-ui-dist"
INICIO = """SwaggerUIBundle({url:'/openapi.json',dom_id:'#swagger-ui',
validatorUrl:null,queryConfigEnabled:false,presets:[SwaggerUIBundle.presets.apis]})"""
PADRAO = "default-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'"


def assinatura(texto):
    resumo = hashlib.sha256(texto.encode()).digest()
    return "'sha256-" + b64encode(resumo).decode() + "'"


script = GUIA.split("<script>", 1)[1].split("</script>", 1)[0]
POLITICAS = {
    "/": PADRAO + f"; script-src {assinatura(script)}; style-src 'unsafe-inline'; img-src data:",
    "/docs": PADRAO + f"; script-src 'self' {assinatura(INICIO)}; style-src 'self' 'unsafe-inline'; "
             "img-src 'self' data:; connect-src 'self'; font-src 'self' data:",
}


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def demonstracao():
    return GUIA


@app.get("/docs", response_class=HTMLResponse, include_in_schema=False)
def documentacao():
    return f"""<!doctype html><html lang="pt-BR"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <title>Passo a Passo API</title><link rel="icon" href="data:,">
    <link rel="stylesheet" href="/docs/swagger-ui.css">
    <div id="swagger-ui"></div><script src="/docs/swagger-ui-bundle.js"></script>
    <script>{INICIO}</script></html>"""


@app.get("/docs/swagger-ui.css", include_in_schema=False)
def estilos():
    return FileResponse(SWAGGER / "swagger-ui.css", media_type="text/css")


@app.get("/docs/swagger-ui-bundle.js", include_in_schema=False)
def javascript():
    return FileResponse(SWAGGER / "swagger-ui-bundle.js", media_type="text/javascript")
