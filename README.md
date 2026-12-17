# Passo_a_Passo
Transforma situações cotidianas em pequenas sequências previsíveis, ajudando a reduzir a ansiedade diante do desconhecido.


[Baixar o guia para uso offline](https://raw.githubusercontent.com/rafaelrmayer/Passo_a_Passo/main/Passo-a-Passo.html)

Desenvolvida por Rafael Ricardo Mayer.

Versão 0.1.0 em português do Brasil. 25 situações em sete categorias.
Roteiros ilustrativos para antecipar experiências. Cada pessoa pode adaptar a sequência.
O conteúdo ainda precisa de revisão com pessoas neurodivergentes. Não substitui orientações da equipe local.

## Executar com Python 3.12 em um ambiente virtual

```sh
npm ci --ignore-scripts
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

Use Python 3.12 e Node 22 com npm para instalar o Swagger localmente.

```sh
npm ci --ignore-scripts && python -m pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port $PORT --no-access-log --no-server-header --limit-concurrency 64
```

Verifique a saúde em /v1/categorias. Mantenha node_modules disponível no servidor.
O limite compartilhado por processo admite picos de 120 requisições e repõe 60 por segundo. Em caso de HTTP 429, aguarde o intervalo indicado por Retry-After. A saturação pode afetar todos os usuários. Reavalie os limites e a proteção na borda conforme o tráfego.

## Privacidade e segurança

A aplicação dispensa cadastro e cookies. A seleção no guia é local. O Swagger usa arquivos do próprio servidor. A hospedagem pode registrar IP e rota, inclusive a situação consultada diretamente na API. Evite dados pessoais nas URLs. Antes do lançamento, confira HTTPS, retenção e acesso aos registros do provedor.

O GitHub Actions verifica testes, Bandit, pip-audit e npm audit em PRs, na main e semanalmente. O Dependabot propõe atualizações semanais.
