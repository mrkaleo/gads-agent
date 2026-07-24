# gads-agent — gestor de tráfego de Google Ads para Claude Code

Um agente de Google Ads que roda dentro do [Claude Code](https://claude.com/claude-code): um CLI enxuto (`gads`) que fala com a Google Ads API, mais um `CLAUDE.md` que ensina o modelo a operar contas como um gestor de tráfego sênior — com briefing por cliente, regras de autonomia e histórico do que foi feito.

Não é um dashboard nem um SaaS. É a estrutura mínima para você conversar com o Claude Code e ele analisar, negativar termos, ajustar campanhas e registrar tudo — sem inventar métrica e sem estourar verba.

## O que tem aqui

| Peça | Para que serve |
|---|---|
| `tools/gads.py` + `tools/gads_lib/` | CLI da Google Ads API: relatórios, GAQL livre, negativação, campanhas, anúncios, keywords |
| `CLAUDE.md` | As instruções do agente: processo de trabalho, regras de autonomia, rotina diária, formato do histórico |
| `contas/_template/briefing.md` | Modelo de briefing — metas, verba, segmentação e limites de autonomia por cliente |
| `.claude/settings.json` | Permissões do projeto para o Claude Code |

## Instalação

Requer Python 3.10+.

```bash
git clone https://github.com/mrkaleo/gads-agent.git
cd gads-agent
python3 -m venv .venv
.venv/bin/pip install -r tools/requirements.txt
```

## Credenciais

O CLI lê `google-ads.yaml` na raiz do projeto (já está no `.gitignore` — nunca versione).

```bash
cp google-ads.yaml.example google-ads.yaml
```

Preencha os cinco valores:

- **`developer_token`** — no painel da sua conta MCC: *Ferramentas e configurações → Configuração → Central de API*. Contas novas saem com acesso de teste; peça acesso básico para operar contas reais.
- **`client_id` / `client_secret`** — crie um projeto no [Google Cloud Console](https://console.cloud.google.com/), ative a **Google Ads API** e gere credenciais OAuth 2.0 do tipo *App para computador*.
- **`refresh_token`** — gere uma vez com o utilitário oficial da biblioteca:
  ```bash
  .venv/bin/python -m google.ads.googleads.util.generate_user_credentials
  ```
  (ou siga o [guia de OAuth da Google Ads API](https://developers.google.com/google-ads/api/docs/oauth/overview))
- **`login_customer_id`** — o ID da sua MCC, só dígitos, sem hífens.

Teste a conexão:

```bash
.venv/bin/python tools/gads.py accounts
```

## Uso do CLI

Todo comando exige `--customer-id` (com ou sem hífens) e toda mutação aceita `--dry-run`.

```bash
# contas sob a MCC
gads accounts

# relatórios prontos: campaigns, search_terms, keywords, geo, hours
gads report search_terms --customer-id 123-456-7890 --days 7
gads report campaigns    --customer-id 123-456-7890 --days 30 --json

# GAQL livre
gads query --customer-id 123-456-7890 "SELECT campaign.name, metrics.clicks FROM campaign"

# negativar termo (PHRASE por padrão)
gads negate --customer-id 123-456-7890 --campaign-id 456 "curso gratis" --dry-run

# IDs de localização
gads geo "Curitiba"

# estrutura: campanhas nascem PAUSADAS
gads campaign create --customer-id 123-456-7890 --help
gads adgroup  create --customer-id 123-456-7890 --help
gads ad create-rsa   --customer-id 123-456-7890 --help
gads keyword add     --customer-id 123-456-7890 --help
```

`--help` funciona em qualquer nível. Um alias ajuda:

```bash
alias gads='.venv/bin/python tools/gads.py'
```

## Uso com o Claude Code

O jeito pretendido de usar isto é abrir o Claude Code na raiz do projeto e conversar. O `CLAUDE.md` faz o modelo seguir sempre a mesma ordem: identificar a conta → ler o briefing → ler o histórico recente → analisar dados reais → registrar o que fez.

Para adicionar um cliente:

```bash
mkdir -p contas/meu-cliente/{historico,relatorios}
cp contas/_template/briefing.md contas/meu-cliente/briefing.md
```

Preencha o briefing — em especial **"O que NÃO é o negócio"** (é o que orienta a negativação) e a seção **Limites de autonomia**, que sobrepõe o `CLAUDE.md`. Depois é só pedir:

> rotina diária da conta meu-cliente

O agente vai analisar termos de busca dos últimos 7 dias, checar ritmo de gasto contra a verba, procurar keywords sangrando, aplicar o que o briefing autoriza e listar o resto como proposta.

### Regras de autonomia

O agente aplica direto apenas duas coisas: negativar termos claramente irrelevantes ao negócio descrito no briefing, e pausar keyword com gasto relevante e zero conversão quando o briefing define esse limiar. Todo o resto — criar/pausar campanha, mexer em orçamento ou lances, editar anúncios, alterar localizações — exige sua confirmação explícita na sessão. Termos duvidosos ele não negativa: lista com custo, cliques e conversões para você decidir.

Três coisas são proibidas sempre, mesmo com sua aprovação: mexer em credenciais ou vínculos da MCC, ultrapassar o teto mensal do briefing, e remover listas de negativas compartilhadas ou apagar campanhas (remover ≠ pausar).

Ajuste esses limites no `CLAUDE.md` conforme o seu apetite de risco — mas leia antes de afrouxar.

## Testes

```bash
.venv/bin/python -m pytest tools/tests -q
```

## Aviso

Este projeto muta contas de Google Ads reais e gasta dinheiro real. Use `--dry-run` antes de qualquer mutação nova, revise as regras de autonomia antes de operar contas de clientes, e trate o `google-ads.yaml` como senha — um único token cobre todas as contas sob a sua MCC.

## Licença

MIT — veja [LICENSE](LICENSE).
