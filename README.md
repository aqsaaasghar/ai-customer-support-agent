# AI-Powered Customer Support Agent

An AI agent that reads customer support tickets, classifies them with a trained ML model,
replies to simple queries using a knowledge base, and escalates complex or sensitive cases
to a human. Everything is tracked on an admin dashboard.

5th Semester AI Course Project — Aqsa Asghar (AI / backend) and Hiba Akram (frontend dashboard).

## Why this project

Support teams spend most of their time sorting tickets and answering the same questions.
This system automates the repetitive part and keeps humans for cases that need judgment.

## Features

- Ticket classification into billing, technical, complaint, refund and general
- Hybrid design: classical ML classifier + LLM agent with tool calling (Gemini)
- Auto-reply from a knowledge base; escalation for complaints, legal/fraud/security keywords and low-confidence cases
- Status tracking: pending, resolved, awaiting_customer, escalated
- Dashboard: ticket list and filters, ticket details, escalation queue, analytics, customer portal
- Supports English and Roman Urdu tickets

## How it works

```
Customer ticket
      |
      v
[Classifier]  TF-IDF + Logistic Regression  ->  category + confidence
      |
      v
[Safety rules]  complaint / low confidence / risk keywords  ->  escalate
      |
      v
[Gemini agent]  tools: search_kb, escalate_ticket_tool  ->  reply or escalate
      |
      v
[Supabase]  ticket, category, status, reply, reason
      |
      v
[React dashboard]
```

## Tech stack

| Part | Technology |
|---|---|
| Classifier | Python, scikit-learn (TF-IDF, Logistic Regression, Naive Bayes) |
| LLM agent | Google Gemini API (function calling) |
| Backend | FastAPI, Uvicorn |
| Database | Supabase (PostgreSQL) |
| Frontend | React, Vite |
| Knowledge base | JSON / CSV FAQ |

## Project structure

```
agent.py          agent logic: rules + Gemini tool calling
api.py            FastAPI endpoints
db.py             Supabase access
tools.py          classifier, knowledge base search, escalation
train.py          classifier training and evaluation
eval_agent.py     agent evaluation on test tickets
ml/               datasets and the trained model
src/App.jsx       dashboard
```

## Setup

### 1. Backend

```bash
python -m venv venv312
venv312\Scripts\activate
pip install -r requirements.txt
```

Create a `.env` file (see `.env.example`):

```
SUPABASE_URL=
SUPABASE_KEY=
GEMINI_API_KEY=
```

Run:

```bash
uvicorn api:app --reload --port 8000
```

API docs: http://localhost:8000/docs

### 2. Frontend

```bash
npm install
npm run dev
```

Open http://localhost:5173

### 3. Database

A `tickets` table in Supabase with columns:
`id, content, category, confidence, status, reply, reason, handled_by, created_at`.

## API endpoints

| Method | Path | Purpose |
|---|---|---|
| POST | /tickets | Submit a ticket (classify, agent decides) |
| GET | /tickets | List tickets (`status`, `category` filters) |
| GET | /tickets/{id} | Ticket details |
| PATCH | /tickets/{id} | Update status or reply (human agent) |
| GET | /stats | Dashboard statistics |

## Results

### Classifier

- A public Kaggle customer-support dataset was tested first. Accuracy was **19.8%**, which is
  random level for 5 classes, because its text and labels are unrelated.
  So we trained on the Bitext support dataset plus our own English and Roman Urdu tickets.
- Bitext test accuracy: **0.9951%**
- Real-style test (held-out English and Roman Urdu tickets): **91.5%** (43 of 47).
  This test set is small, so real-world accuracy may be lower.

### Agent Evaluation

Evaluated on a set of 40 test tickets (English, Roman Urdu, mixed language, and junk inputs) with a confidence threshold of 0.60, using `gemini-3.1-flash-lite`.

| Metric | Result |
|---|---|
| Agent decision accuracy (reply vs escalate) | 92.5% (37/40) |
| Classifier accuracy on these tickets | 100% (40/40) |
| Correct auto-replies | 21/24 |
| Correct escalations | 16/16 |
| Replies with leftover placeholders | 0/21 |

All 3 wrong decisions were on the safe side: the agent escalated to a human instead of sending a possibly wrong reply. One was due to missing delivery-time information in the knowledge base, and two were order-tracking questions whose classifier confidence (0.49 and 0.58) fell just below the 0.60 threshold. Adding delivery and tracking articles and more tracking examples to the training data would fix these.

## Limitations

- **Gmail access:** the Google OAuth app runs in Testing mode, so only added test users can connect and the login expires after about a week. Public use needs Google's app verification.
- **Single mailbox:** one Gmail account is connected at a time. Serving several companies would need per-company accounts and data separation (multi-tenant design).
- **No staff login:** the dashboard and API are not password protected yet.
- **Manual email fetching:** emails are fetched when the *Fetch emails* button is pressed, not automatically.
- **Local deployment:** the system runs on a local machine and is not deployed to a server.
- **LLM free tier:** the Gemini free tier allows only about 5 requests per minute and a small daily quota, which limits traffic.
- **Fixed categories and knowledge base:** the classifier has 5 fixed categories and the knowledge base is general, so each company would need its own FAQs and retraining.

## Future Work

- Add staff login and roles.
- Automatically check the inbox every few minutes.
- Support several companies, each with their own mailbox and knowledge base.
- Deploy the backend and dashboard to the cloud.
- Support more languages, including better Urdu handling for risk words.
- Add a page to browse and edit knowledge base articles.
- Collect customer feedback on AI replies to improve the model.

