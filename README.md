# Passo_a_Passo
Transforma situações cotidianas em pequenas sequências previsíveis, ajudando a reduzir a ansiedade diante do desconhecido.


[Baixar o guia para uso offline](https://raw.githubusercontent.com/rafaelrmayer/Passo_a_Passo/main/Passo-a-Passo.html)

Desenvolvida por Rafael Ricardo Mayer.

Versão 0.1.0 em português do Brasil. 25 situações em sete categorias.
Roteiros ilustrativos para antecipar experiências. Cada pessoa pode adaptar a sequência.
O conteúdo ainda precisa de revisão com pessoas neurodivergentes. Não substitui orientações da equipe local.

## Executar com Python 3.12 em um ambiente virtual

```sh
python -m pip install -r dev.txt
python -m pytest -q
python -m uvicorn main:app --no-access-log
```

Acesse http://127.0.0.1:8000/ para testar e /docs para usar o Swagger.
O contrato está em /openapi.json. A demonstração usa o mesmo catálogo em memória.
Para gerar uma cópia independente, execute na pasta do projeto.

```sh
python -c "from main import demonstracao, Path; Path('guia.html').write_text(demonstracao(), encoding='utf-8')"
```

## Consultas GET

- /v1/categorias retorna identificadores, nomes e quantidades.
- /v1/situacoes lista os resumos. Use /v1/situacoes?categoria=saude para filtrar.
- /v1/situacoes/dentista retorna o roteiro. Apresente etapas em ordem e acrescente fim como última etapa. Mantenha o aviso visível. A frase de apoio é opcional.
- Categoria ou identificador desconhecido retorna HTTP 404 com detail em português.

## Hospedagem

Instale com pip install -r requirements.txt e inicie com
`uvicorn main:app --host 0.0.0.0 --port $PORT --no-access-log`.
Verifique a saúde em /v1/categorias.

O app não exige cadastro, não grava histórico e não usa rastreadores. Use apenas identificadores do catálogo nas URLs. A hospedagem pode registrar IP e rota. Antes de publicar, revise retenção e acesso a esses registros. A interface Swagger padrão carrega recursos externos de cdn.jsdelivr.net e fastapi.tiangolo.com. A página principal e o guia independente dispensam esses recursos.
