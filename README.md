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

Calls are **simulated** by default: they ring in the browser and are spoken by your computer's voices. They never reach the patient's phone. Keep CareLingo open in a tab: a call waits up to 10 minutes to be shown, then rings for 90 seconds before it counts as missed. Calls due together ring one after another.

| Command | What it does |
|---|---|
| `npm test` | Backend tests (needs the database: `npm run dev` or `npm run db`) |
| `npm run check` | Lints and builds the frontend |
| `npm start` | Runs the built site the way a server does, on port 5001 |

## How it works

- **Timing.** Schedules are weekly, in the patient's timezone. The scheduler checks every 10 seconds, never rings early, and still rings up to 10 minutes late if the server was down. A unique database index stops a dose from ringing twice.
- **Words.** The reminder sentence, common doses ("2 tablets", "1/2 tablet", "10 units") and common notes ("with food") are built in, in `shared/phrases.json`. Any other dose or note goes to Google Translate through an unofficial free library that is often unavailable. The guardian can always check and correct Google's words. If it fails, that part is spoken in English, the guardian sees a warning, and CareLingo tries again every 15 minutes.
- **Privacy.** Names, phone numbers and medication names are not sent to Google, but a custom dose or note is sent exactly as typed, so don't put names in it. With Twilio on, Twilio receives the phone number and the whole message.

> The built-in translations have not been reviewed by fluent speakers. Have that done before real patients rely on them.

## Real phone calls

Before switching this on for anyone but yourself, add a daily call limit and a way for patients to consent: today, anyone with an account can have any number called. Doses due together would also place several calls to one phone at once.

Twilio is paid after its trial credit, and trial accounts can only call numbers you've verified. In `backend/.env`:

```
CALL_PROVIDER=twilio
TWILIO_ACCOUNT_SID=...
TWILIO_AUTH_TOKEN=...
TWILIO_PHONE_NUMBER=+1...
```

Restart `npm run dev`. Calls are logged as "placed", because finding out whether someone answered needs a public web address for Twilio to report to.

## Put it online

Free, for demos and testing. **Don't rely on it for real patients:** Render says its free services can restart at any time and aren't for production.

| Service | Job |
|---|---|
| [Render](https://render.com) | Runs everything in `render.yaml`. Never add a card: without one it pauses at the free limits, with one it bills you |
| [MongoDB Atlas](https://www.mongodb.com/atlas) | The database (free cluster) |
| [cron-job.org](https://cron-job.org) | Opens `/api/health` every 5 minutes, so Render doesn't put the app to sleep, and emails you if reminders stop |

1. **Atlas:** create a free cluster in AWS N. Virginia and a database user that can only read and write the `carelingo` database.
2. **Render:** New > Blueprint, and pick this repo. Enter `MONGODB_URI` (the Atlas address with that user's password) and `SIGNUP_CODE` (8+ characters; people need it to create an account).
3. **Atlas > Network Access:** add the addresses listed in Render under Connect > Outbound. The app keeps retrying until it gets in.
4. **cron-job.org:** request `https://<your-app>.onrender.com/api/health` every 5 minutes. Turn on emails for failures *and* for the job being disabled: it stops itself after about two hours of failures.

Afterwards:

- **Update:** push to `main`. Render deploys once the GitHub checks pass.
- **Change the invite code:** Render > Environment > `SIGNUP_CODE`. Existing accounts keep working.
- **Logs:** Render > Logs.
- **Backup:** the free Atlas tier has none. Run `npm run backup` now and then.
- `/api/live` tells Render whether to restart the app. `/api/health` also fails when the database is down, which a restart wouldn't fix.

## Layout

```
shared/phrases.json     reminder text in every language
backend/                Flask API and scheduler
  schedule.py             when doses are due (pure logic)
  messages.py             what the patient hears
  scheduler.py            rings due doses
  wsgi.py                 entry point on a server (gunicorn.conf.py starts the scheduler)
  calls/                  simulated and Twilio providers
  routes/                 API endpoints, all under /api
frontend/src/           React website
  pages/  components/  lib/
schema.txt              database collections
render.yaml             hosting setup
```

Built by Samin Sarker, Tahmid and Raza Chowdhury, starting at DevFest 2025.
