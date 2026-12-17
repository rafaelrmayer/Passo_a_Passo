import pytest
from fastapi.testclient import TestClient
from main import app, dados

client = TestClient(app)


def test_catalogo():
    cats = client.get("/v1/categorias").json()
    assert len(cats) == 7
    ids = []
    for cat in cats:
        rows = client.get("/v1/situacoes", params={"categoria": cat["id"]}).json()
        assert len(rows) == cat["quantidade"] > 0
        assert all(r["categoria"] == cat["id"] for r in rows)
        ids.extend(r["id"] for r in rows)
    assert len(set(ids)) == len(ids) == len(client.get("/v1/situacoes").json()) == 25


@pytest.mark.parametrize("slug", dados)
def test_situacao(slug):
    r = client.get("/v1/situacoes/" + slug)
    assert r.status_code == 200 and "set-cookie" not in r.headers
    s = r.json()
    assert s["id"] == slug and len(s["etapas"]) >= 2
    assert all(s[k] for k in ["aviso", "estimulos", "mudanca", "apoio", "fim"])


def test_erros():
    for url in ["/v1/situacoes/xyz", "/v1/situacoes?categoria=xyz"]:
        r = client.get(url)
        assert r.status_code == 404 and "xyz" not in r.text
    assert client.post("/v1/situacoes").status_code == 405


def test_docs():
    assert "SwaggerUIBundle" in client.get("/docs").text
    assert len(client.get("/openapi.json").json()["paths"]) == 3
    assert "Consulta no dentista" in client.get("/").text
