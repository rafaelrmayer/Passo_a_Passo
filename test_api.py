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


def test_privacidade():
    from pathlib import Path
    guia = client.get("/")
    assert guia.content == Path("Passo-a-Passo.html").read_bytes()
    assert "Privacidade" in guia.text
    for r in (guia, client.get("/docs"), client.get("/v1/situacoes/xyz")):
        csp = r.headers["content-security-policy"]
        assert "frame-ancestors 'none'" in csp and "default-src 'none'" in csp
        assert "unsafe-eval" not in csp and "set-cookie" not in r.headers
        assert r.headers["cache-control"] == "no-store"


def test_swagger_local():
    assert "https://" not in client.get("/docs").text
    assert client.get("/docs/oauth2-redirect").status_code == 404
    for arquivo in ("swagger-ui.css", "swagger-ui-bundle.js"):
        assert client.get("/docs/" + arquivo).status_code == 200


def test_limite(monkeypatch):
    import main
    limite = main.Limite(taxa=0, capacidade=1)
    monkeypatch.setattr(main, "limite", limite)
    assert client.get("/").status_code == 200
    r = client.get("/")
    assert r.status_code == 429 and r.headers["retry-after"] == "1"
    limite.taxa = 1
    limite.atualizado -= 2
    assert client.get("/").status_code == 200
