# JT's Kingshot Planner: KvK Sign-ups

A free, fan-made KvK sign-up site for the mobile game **Kingshot**, hosted on GitHub Pages with a Firebase (Firestore) backend.

## Features

- **Account check**: players set a mood (emoji + title) picked for their player ID and upload a profile screenshot; Gemini AI checks the mood and player ID.
- **AI auto-fill**: speedups, True Gold and Dust are read from the players' screenshots.
- **Pick days and times**: up to 3 main times per day plus optional flexible times, with live rankings showing who else wants each time.
- **Change times or opt out** after signing up (unlocked by the mood check).
- **Admin**: approve / decline / remove, rankings by speedups + True Gold + Dust, times by day, schedule with auto-assign, CSV export.

Database security lives in `firestore.rules` (republish it in the Firebase console after changes). Firebase settings are in `firebase-config.js`.

Not affiliated with or endorsed by Century Games.
