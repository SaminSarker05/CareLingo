# CareLingo

Medicine reminders by phone, spoken in the patient's own language. A family member (the *guardian*) sets a weekly schedule; at each dose time CareLingo calls the patient (the *recipient*) and says what to take.

It supports 13 languages: English, Hindi, Mandarin, Cantonese, Arabic, Tamil, Vietnamese, Spanish, French, German, Brazilian Portuguese, Korean and Japanese.

**Contents:** [Architecture](#architecture) · [How a reminder works](#how-a-reminder-works) · [Data model](#data-model) · [API](#api) · [Run it locally](#run-it-locally) · [Configuration](#configuration) · [Deployment](#deployment) · [Limitations](#limitations) · [Code map](#code-map)

## Architecture

```mermaid
flowchart LR
    guardian(["Guardian's browser<br/>React app"])
    patient(["Patient's phone"])
    twilio["Twilio"]
    google["Google Translate"]
    cron["cron-job.org"]

    subgraph render["Render: one Gunicorn process"]
        api["Flask API<br/>8 threads, also serves the website"]
        scheduler["Scheduler thread<br/>checks every 10 s"]
    end

    db[("MongoDB Atlas")]

    guardian -- "HTTPS, JSON" --> api
    api <--> db
    scheduler <--> db
    scheduler -- "place a call" --> twilio
    api -- "Call now" --> twilio
    twilio -- "rings" --> patient
    twilio -- "fetches the words" --> api
    api -. "custom text only" .-> google
    scheduler -. "retries" .-> google
    cron -. "keeps it awake" .-> api
```

| Layer | Technology | Role |
|---|---|---|
| Frontend | React 19, TypeScript, Vite 6, Tailwind 4 | Single-page app. In production, Flask serves the built files, so there is one address and no CORS |
| API | Python 3.12, Flask 3, Gunicorn | JSON under `/api`: accounts, people, medications, calls |
| Auth | PyJWT, Werkzeug scrypt | Password hashes, and signed tokens that last 7 days |
| Scheduler | APScheduler, in a background thread | Finds due doses and places calls |
| Database | MongoDB (PyMongo) | All state, plus the index that prevents double calls |
| Calls | Twilio Voice, or simulated in the browser | Chosen by `CALL_PROVIDER` |

**The app must run as exactly one process.** The scheduler and the rate-limit counters live in its memory. [`gunicorn.conf.py`](gunicorn.conf.py) starts the scheduler inside the worker that serves requests.

## How a reminder works

```mermaid
sequenceDiagram
    participant S as Scheduler
    participant DB as MongoDB
    participant T as Twilio
    participant P as Patient's phone
    participant A as Flask API

    loop every 10 seconds
        S->>DB: Find active prescriptions
        S->>S: Any dose due now?
    end
    S->>DB: Insert call log (status: placing)
    Note over S,DB: Unique index: one call per dose
    S->>T: Create call (to, from, url)
    T-->>S: Accepted, call SID
    S->>DB: status: placed
    T->>P: Ring
    P-->>T: Pick up
    T->>A: Request /api/calls/words/(signed token)
    A->>DB: Load the call's message
    A-->>T: TwiML: what to say, and in which language
    T->>P: Speak the reminder twice
```

**Timing** ([`schedule.py`](backend/schedule.py)). A schedule is a list of weekday and time pairs in the patient's timezone, converted to UTC for comparison. A dose never rings early, and still rings up to 10 minutes late if the server was down.

**No double calls** ([`scheduler.py`](backend/scheduler.py), [`db.py`](backend/db.py)). The call log is inserted *before* the call is placed. A unique index on prescription, date and time means only one insert can succeed, even if two servers overlap during a deploy.

**Words** ([`messages.py`](backend/messages.py)). The message is built when a medication is saved, not when the call is placed. Each part uses the first source available:

1. the guardian's own translation
2. a built-in phrase from [`shared/phrases.json`](shared/phrases.json), such as "2 tablets" or "with food"
3. Google Translate, through an unofficial free library that is often unavailable
4. English, with a warning to the guardian and a retry every 15 minutes

The result is a list of `{lang, text}` segments, so one message can switch voices partway through.

**Two call providers** ([`calls/`](backend/calls)). Both have the same `place()` function:

- `simulated` rings in the guardian's open browser tab, which asks `/api/calls/next` every 3 seconds. The browser speaks the message. The patient's phone never rings.
- `twilio` places a real call.

```mermaid
stateDiagram-v2
    [*] --> placing: dose claimed
    placing --> waiting: simulated
    placing --> placed: Twilio accepted
    placing --> failed: Twilio refused
    waiting --> ringing: shown in a browser
    waiting --> missed: 10 min, never shown
    ringing --> answered: Answer
    ringing --> missed: Don't answer, or 90 s
```

`placed` means Twilio accepted the call, not that anyone answered. If the server dies during `placing`, a simulated call is deleted so it can be tried again, while a Twilio call becomes `failed`, because it may already have rung.

## Data model

```mermaid
erDiagram
    guardians ||--o{ recipients : "looks after"
    recipients ||--o{ prescriptions : "takes"
    prescriptions ||--o{ call_logs : "produces"

    guardians {
        ObjectId _id
        string email "unique"
        string password_hash "scrypt"
    }
    recipients {
        ObjectId _id
        ObjectId guardian_id
        string phone "E.164"
        string language "such as hi-IN"
        string timezone "such as Asia/Kolkata"
    }
    prescriptions {
        ObjectId _id
        ObjectId recipient_id
        string medication
        string dosage
        array schedule "day and time pairs"
        string status "active, paused or done"
        object message "prebuilt words"
    }
    call_logs {
        ObjectId _id
        ObjectId prescription_id
        string kind "scheduled or test"
        string date "patient's local date"
        string scheduled_time
        string status
        object message "copied, so history survives edits"
    }
```

This shows the main fields. [`schema.txt`](schema.txt) has all of them.

## API

Every route starts with `/api`. "Token" means an `Authorization: Bearer <token>` header. Errors are always `{"message": "..."}`.

| Method and path | Auth | Purpose |
|---|---|---|
| `POST /register`, `POST /login` | None, rate limited | Returns a token. Registering needs the invite code if one is set |
| `GET /settings` | None | Call provider, and whether sign-up needs a code |
| `GET /live` | None | Is the process working? Render restarts it if not |
| `GET /health` | None | Are reminders going out? Also fails if the database is down |
| `GET, PUT /guardians/me` | Token | Your own profile. The website doesn't use it yet |
| `GET, POST /recipients` | Token | List or add people |
| `GET, PUT, DELETE /recipients/:id` | Token | One person, with medications and week |
| `POST /prescriptions` | Token | Add a medication |
| `PUT, DELETE /prescriptions/:id` | Token | Edit, pause or delete it |
| `POST /prescriptions/:id/call` | Token, rate limited | "Call now" |
| `GET /calls/recipient/:id` | Token | Last 50 calls |
| `POST /calls/next` | Token | Simulated only: the call ringing now, or `null` |
| `POST /calls/:id/answer`, `/decline` | Token | Simulated only |
| `GET, POST /calls/words/:token` | Signed link, 15 min | Twilio fetches the words here |

Every token route checks that the record belongs to the logged-in guardian.

## Run it locally

You need Node.js 20+, Python 3.11+ and MongoDB (`brew tap mongodb/brew && brew install mongodb-community`; no need to start it).

```bash
npm run setup   # once: installs packages, creates backend/.env
npm run dev     # starts the database, API and website
```

Open http://localhost:5173. For sample data, run `npm run seed` in a second terminal and log in as `demo@carelingo.test` / `carelingo-demo`.

| Command | What it does |
|---|---|
| `npm test` | Backend tests (needs the database: `npm run dev` or `npm run db`) |
| `npm run check` | Lints and builds the frontend |
| `npm start` | Runs the built site as a server does, on port 5001 |
| `npm run backup` | Exports the online database |

In development, Vite serves the website on port 5173 and forwards `/api` to Flask on port 5001. MongoDB uses port 27018.

## Configuration

Set in `backend/.env` locally, or in Render under Environment. [`config.py`](backend/config.py) checks them at startup and refuses to run with unsafe production settings.

| Variable | Notes |
|---|---|
| `SECRET_KEY` | Signs tokens. 32+ characters. `npm run setup` or Render generates it |
| `MONGODB_URI` | Required in production |
| `SIGNUP_CODE` | Invite code, 8+ characters. Required in production; blank locally means open sign-up |
| `CALL_PROVIDER` | `simulated` (default) or `twilio` |
| `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN` | From the Twilio Console |
| `TWILIO_PHONE_NUMBER` | The number calls come *from*, like `+12125551234` |
| `PUBLIC_URL` | Where Twilio fetches the words. Automatic on Render. If blank, the words are sent with the request, which Twilio trials refuse. So trial calls work from the deployed site, not from localhost |
| `APP_ENV` | `production` on a server |

## Deployment

This setup costs nothing and suits demos and testing.

| Service | Job |
|---|---|
| [Render](https://render.com) | Runs the app from [`render.yaml`](render.yaml). Never add a card: without one it pauses at the free limits, with one it bills you |
| [MongoDB Atlas](https://www.mongodb.com/atlas) | Free database cluster |
| [Twilio](https://www.twilio.com) | Real calls. The trial lasts 30 days, includes 75 call minutes, and only calls numbers you've verified |
| [cron-job.org](https://cron-job.org) | Opens `/api/health` every 5 minutes. Without it, Render sleeps after 15 quiet minutes and **scheduled calls stop** |

1. **Atlas:** create a free cluster in AWS N. Virginia, and a database user with `readWrite` on the `carelingo` database.
2. **Render:** New > Blueprint, and pick this repo. Enter `MONGODB_URI`, `SIGNUP_CODE` and `CALL_PROVIDER` (`simulated` to start).
3. **Atlas > Network Access:** add the addresses listed in Render under Connect > Outbound. The app keeps retrying until it gets in.
4. **cron-job.org:** request `https://<your-app>.onrender.com/api/health` every 5 minutes. Turn on emails for failures *and* for the job being disabled.
5. **Twilio, when you want real calls:** add the three `TWILIO_` variables in Render and set `CALL_PROVIDER` to `twilio`.

To update, push to `main`: Render deploys once the [GitHub checks](.github/workflows/ci.yml) pass, or use Manual Deploy.

**Troubleshooting:** open `/api/health`. The `scheduler` field says `running`, or why it isn't. `OperationFailure` means Atlas refused the username, password or permissions. If a call is refused, the app shows Twilio's reason.

## Limitations

- **Not for patients who depend on it.** Render says its free services can restart at any time and aren't for production.
- **Translations are unreviewed.** Have fluent speakers check the built-in phrases before real use.
- **No proof of answering.** Twilio's call results aren't tracked yet.
- **Missing safeguards for wider use.** There is no daily call limit and no record of patient consent, so anyone with an account can have any number called. Doses due together place separate calls to the same phone at once.
- **Privacy.** Twilio receives the phone number and the whole message. Google receives only custom doses and notes, exactly as typed, so don't put names in them.

## Code map

```
backend/
  app.py                  Flask setup, login, health checks, serves the website
  config.py               settings and startup checks
  auth.py                 login tokens and Twilio's signed links
  schedule.py             when doses are due (pure logic, no database)
  scheduler.py            finds due doses and places calls
  messages.py             builds what the patient hears
  calls/                  simulated and Twilio providers
  routes/                 API endpoints: guardians, recipients, prescriptions, calls
  validation.py           checks all input
  rate_limits.py          limits per visitor
  db.py                   connection and indexes
  wsgi.py                 entry point on a server
  tests/
frontend/src/
  pages/                  Home, People, Person
  components/             forms, pill box, incoming call screen
  lib/                    speech, ringtone, live refresh, formatting
  api.ts                  every request to the backend
shared/phrases.json       built-in wording, used by both sides
gunicorn.conf.py          starts the scheduler on a server
render.yaml               hosting setup
schema.txt                every database field
```

Built by Samin Sarker, Tahmid and Raza Chowdhury, starting at DevFest 2025.
