import csv
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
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
              redoc_url=None, swagger_ui_parameters={"validatorUrl": None})


@app.middleware("http")
async def cabecalhos(request, call_next):
    response = await call_next(request)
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


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def demonstracao():
    import json
    payload = json.dumps([CATEGORIES, [s.model_dump() for s in dados.values()]],
                         ensure_ascii=False).replace("<", r"\u003c")
    return (BASE / "pagina.html").read_text(encoding="utf-8").replace("/*DADOS*/", payload)
