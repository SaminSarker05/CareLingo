# CareLingo

Medicine reminders, spoken in the patient's own language. A family member sets the schedule; CareLingo calls at the right time and says what to take.

Works in 13 languages: English, Hindi, Mandarin, Cantonese, Arabic, Tamil, Vietnamese, Spanish, French, German, Brazilian Portuguese, Korean and Japanese.

## Run it locally

You need Node.js 20+, Python 3.11+ and MongoDB (`brew tap mongodb/brew && brew install mongodb-community`; no need to start it).

```bash
npm run setup   # once: installs packages, creates backend/.env
npm run dev     # starts the database, backend and website
```

Open http://localhost:5173. For sample data, run `npm run seed` in a second terminal and log in as `demo@carelingo.test` / `carelingo-demo`.

Calls are **simulated** by default: they ring in the browser and are spoken by your computer's voices. Keep CareLingo open in a tab, or the call is logged as missed after 90 seconds.

| Command | What it does |
|---|---|
| `npm test` | Backend tests (needs the database: `npm run dev` or `npm run db`) |
| `npm run check` | Lints and builds the frontend |

## How it works

- **Timing.** Schedules are weekly, in the patient's timezone. The scheduler checks every 10 seconds, never rings early, and still rings up to 10 minutes late if the server was down. A unique database index stops a dose from ringing twice.
- **Words.** The reminder sentence, common doses ("2 tablets") and common notes ("with food") are built in, in `shared/phrases.json`. Any other dose or note text goes to Google Translate through an unofficial free library that is often unavailable. If it fails, the guardian sees a warning and can type the translation. Until then, that part is spoken in English.
- **Privacy.** Only that custom dose or note text is sent to Google, never names, phone numbers or medication names.

> The built-in translations have not been reviewed by fluent speakers. Have that done before real patients rely on them.

## Real phone calls

Twilio is paid after its trial credit, and trial accounts can only call numbers you've verified. In `backend/.env`:

```
CALL_PROVIDER=twilio
TWILIO_ACCOUNT_SID=...
TWILIO_AUTH_TOKEN=...
TWILIO_PHONE_NUMBER=+1...
```

Restart `npm run dev`. Calls are logged as "placed", because finding out whether someone answered needs a public web address for Twilio to report to.

## Layout

```
shared/phrases.json     reminder text in every language
backend/                Flask API and scheduler
  schedule.py             when doses are due (pure logic)
  messages.py             what the patient hears
  scheduler.py            rings due doses
  calls/                  simulated and Twilio providers
  routes/                 API endpoints, all under /api
frontend/src/           React website
  pages/  components/  lib/
schema.txt              database collections
```

Built by Samin Sarker, Tahmid and Raza Chowdhury, starting at DevFest 2025.
