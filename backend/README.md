# ATCSP – AI telecom customer-service chat

Django + DRF chat where an AI agent (Gemini, function calling) serves telecom
customers, backed by a knowledge base, with automatic hand-off to human agents
and a Redis-based capacity queue.

## Run
```bash
pip install -r requirements.txt
cp .env.example .env          # add GEMINI_API_KEY
# start PostgreSQL and Redis (or set DB_ENGINE=sqlite; Redis is still required)
python manage.py migrate
python manage.py seed_knowledge        # sample FAQ articles (edit in /admin)
python manage.py createsuperuser
python manage.py runserver
```
Quick demo data: `python manage.py seed_demo` (creates `demo_customer` and
`demo_agent`, password `Demo@12345`).

### Account types (all managed from `/admin`)
| Admin section | Who | Logs in at |
|---|---|---|
| **Customer accounts (subscribers)** | a subscriber; MUST be linked to a *Customer* | `/` (customer portal) |
| **Support agents (customer service staff)** | employees who answer chats; never linked to a customer | `/staff` |
| superuser (`createsuperuser`) | administrator | `/admin` |

Create a customer service employee: **Support agents → Add**. Create a subscriber
login: first add the **Customer** (+ **Subscription**), then **Customer accounts → Add**.
Then open <http://127.0.0.1:8000/api/chat/> to chat.

## How a message flows
`POST /api/chat/send/` → hand-off phrases / queue checks → `AIEngineV2`:
1. loads customer context (CRM) + recent history,
2. searches the knowledge base and injects the matches,
3. asks Gemini (persona in `ai_engine/prompt_builder.py`),
4. runs requested tools (`ai_engine/tools/`) in a loop,
5. returns the reply (renewal needs explicit customer confirmation;
   `request_human_agent` moves the chat to the agent queue).

## API
| Method | URL | Who |
|---|---|---|
| POST | `/api/users/login/` (`portal`: customer / staff) | customer / agent |
| GET | `/api/crm/me/overview/` | customer dashboard data |
| POST | `/api/crm/me/renew/`, `/api/crm/me/complaints/` | customer |
| POST | `/api/chat/start/` | customer |
| POST | `/api/chat/send/` | customer |
| GET | `/api/chat/sessions/<id>/messages/?after=<id>` | customer (poll for agent replies) |
| POST | `/api/chat/sessions/<id>/close/` | customer |
| GET | `/api/chat/agent/queue/`, `/agent/my-chats/` | agent |
| POST | `/api/chat/agent/chats/<id>/claim/`, `/reply/`, `/close/` | agent |

## Tests
`DB_ENGINE=sqlite python manage.py test` (Redis calls are mocked in tests).
