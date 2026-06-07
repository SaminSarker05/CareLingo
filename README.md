# CareLingo

Automated medication reminders delivered by voice call — in the patient's native language.

## Problem

Millions of elderly and immigrant patients miss doses because reminders come in a language they don't speak well. CareLingo lets family members ("guardians") schedule medication reminders that are automatically translated and delivered as voice calls in the patient's preferred language.

## Features

- **Guardian-powered** — register, add loved ones as recipients, manage their prescriptions
- **Voice call reminders** — Twilio places automated calls at the scheduled day and time
- **13+ languages** — messages are translated via Google Translate (Hindi, Mandarin, Arabic, Spanish, Vietnamese, and more)
- **Custom weekly schedules** — set any combination of days and times per medication
- **Call history** — per-recipient log of every call attempt and its outcome
- **JWT auth** — stateless token-based authentication; no server-side sessions

## Tech Stack

| Layer | Technology |
|---|---|
| Backend API | Python · Flask · PyJWT |
| Database | MongoDB Atlas (pymongo) |
| Voice Calls | Twilio Voice API |
| Translation | Google Translate (deep-translator) |
| Background Jobs | APScheduler |
| Frontend | React 19 · TypeScript · Tailwind CSS v4 |

## Project Structure

```
DevFest2025/
├── backend/
│   ├── app.py              # Flask app, /register and /login routes
│   ├── auth.py             # JWT creation + require_auth decorator
│   ├── db.py               # MongoDB singleton connection
│   ├── scheduler.py        # APScheduler job: checks & places calls every minute
│   ├── routes/
│   │   ├── guardians.py    # GET/PUT /guardians/me
│   │   ├── recipients.py   # CRUD /recipients
│   │   ├── prescriptions.py# CRUD /prescriptions
│   │   └── call_logs.py    # GET /call-logs/recipient/:id
│   └── requirements.txt
└── frontend/
    └── src/
        ├── App.tsx             # Routing + AuthProvider wrapper
        ├── HomePage.tsx        # Landing page with login/signup modals
        ├── Dashboard.tsx       # Guardian's recipient list
        ├── RecipientPage.tsx   # Prescriptions + call history for one recipient
        ├── SignUpForm.tsx       # Sign-up modal
        ├── AddPrescription.tsx # Add prescription modal
        ├── api.ts              # All fetch calls typed with generics
        ├── types.ts            # Shared TypeScript interfaces + constants
        └── context/
            └── AuthContext.tsx # Token storage + login/logout state
```

## Setup

### Prerequisites

- Python 3.11+
- Node.js 18+
- MongoDB Atlas account (free tier works)
- Twilio account with a voice-capable number

### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and fill in your credentials:

```
DB_PASSWORD=your_mongodb_password
TWILIO_ACCOUNT_SID=ACxxxxxxxxxxxxxxxx
TWILIO_AUTH_TOKEN=your_auth_token
TWILIO_PHONE_NUMBER=+1XXXXXXXXXX
SECRET_KEY=a-long-random-string
```

Start the server (scheduler starts automatically):

```bash
python app.py
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Open [http://localhost:5173](http://localhost:5173).

## User Flow

1. Sign up as a guardian → lands on the dashboard
2. **Add a recipient** — name, phone number (E.164 format), preferred language, timezone
3. Click a recipient card → **add prescriptions** with medication name, dosage, and a weekly schedule
4. The background scheduler checks every minute: when a prescription's scheduled time matches, a translated voice call is placed to the recipient
5. View **call history** per recipient — timestamps, which dose triggered the call, and whether it succeeded

## Supported Languages

English · Hindi · Mandarin · Cantonese · Arabic · Tamil · Vietnamese · Spanish · French · German · Portuguese (Brazil) · Korean · Japanese

## API Reference

```
POST /register          { name, email, password, phone }   → { token, name }
POST /login             { email, password }                → { token, name }

GET  /guardians/me                                         → guardian profile
PUT  /guardians/me      { name?, phone? }

GET  /recipients                                           → [recipient, ...]
POST /recipients        { name, phone, language, timezone }
GET  /recipients/:id
PUT  /recipients/:id    { name?, phone?, language?, timezone? }
DELETE /recipients/:id

GET  /prescriptions/recipient/:id                          → [prescription, ...]
POST /prescriptions     { recipient_id, medication, dosage, instructions, schedule }
PUT  /prescriptions/:id { medication?, dosage?, instructions?, schedule?, status? }
DELETE /prescriptions/:id

GET  /call-logs/recipient/:id                              → [call_log, ...]
```

All routes except `/register` and `/login` require `Authorization: Bearer <token>`.
