# Calendar Notifier (Open Source)

Sistema 100% open-source para enviar lembretes de eventos do Google Calendar por SMS, com Python + FastAPI + PostgreSQL + Docker + Alembic.

## Stack
- **API:** FastAPI
- **Banco:** PostgreSQL
- **ORM:** SQLAlchemy
- **Migrations:** Alembic
- **Calendário:** Google Calendar API (Service Account)
- **SMS:** SMPP (preferencial) ou Kannel/Gammu via HTTP
- **Observabilidade:** logs estruturados em JSON

## Funcionalidades implementadas
1. Leitura de eventos do Google Calendar por `calendar_id` configurável.
2. Endpoint de job `POST /cron/check-events` protegido por `X-CRON-SECRET`.
3. Seleção de eventos que começam em `lead_minutes` com janela de `tolerance_minutes`.
4. Tabela `users` com mapeamento `email -> phone_e164`; envio só para usuários ativos.
5. Anti-duplicação com `UNIQUE(google_event_id, user_id, lead_minutes)` e verificação de `status = SENT`.
6. Envio de SMS via:
   - `SMS_PROVIDER=smpp` (biblioteca open-source `smpplib`)
   - `SMS_PROVIDER=kannel` (HTTP GET no gateway Kannel/Gammu)
7. Logs JSON para processamento por ELK, Loki, etc.

## Estrutura
```text
app/
  api/cron.py
  core/config.py
  core/logging.py
  db/base.py
  db/session.py
  models/user.py
  models/notification.py
  schemas/cron.py
  services/google_calendar.py
  services/sms.py
  services/notifier.py
  main.py
alembic/
  env.py
  versions/20241001_0001_init.py
Dockerfile
docker-compose.yml
.env.example
```

## Pré-requisitos
- Docker e Docker Compose
- Google Workspace com Service Account habilitada no Calendar
- Compartilhar o calendário com o e-mail da Service Account (permissão de leitura)

## Configuração
1. Copie o ambiente:
   ```bash
   cp .env.example .env
   ```
2. Ajuste variáveis no `.env`.
3. Adicione o arquivo da Service Account em `service-account.json` (ou altere `GOOGLE_SERVICE_ACCOUNT_FILE`).

## Subindo localmente
```bash
docker compose up --build
```

A API ficará em `http://localhost:8000`.

## Endpoint de execução (cron)
```bash
curl -X POST "http://localhost:8000/cron/check-events?lead_minutes=15&tolerance_minutes=2" \
  -H "X-CRON-SECRET: super-secret"
```

Resposta:
```json
{
  "processed_events": 3,
  "notified_users": 5,
  "skipped_duplicates": 1
}
```

## Como agendar
Você pode chamar o endpoint por qualquer scheduler open-source:
- cron (Linux)
- Kubernetes CronJob
- Ofelia (Docker cron)

Exemplo com cron (a cada minuto):
```cron
* * * * * curl -s -X POST "http://api:8000/cron/check-events" -H "X-CRON-SECRET: super-secret" >/dev/null 2>&1
```

## Migrations
Rodar manualmente:
```bash
docker compose exec api alembic upgrade head
```

## Segurança e boas práticas
- Não versionar `service-account.json`.
- Rotacionar `CRON_SECRET` periodicamente.
- Configurar TLS no ambiente de produção (reverse proxy).
- Restrição de IP para endpoint `/cron/check-events`.

## Licença
Sugestão: MIT (adicione um arquivo LICENSE se quiser explicitar no repositório).
