# JT's Kingshot Planner: KvK Sign-ups

A free, fan-made KvK sign-up site for the mobile game **Kingshot**, hosted on GitHub Pages with a Firebase (Firestore) backend.

## Kingdoms

Every kingdom has its own sign-ups, schedule and settings (Firestore `kingdoms/{number}/…`), opened with `?k=123`.
A kingdom's leaders set it up on the start page by picking an **admin key**; that key is the password of a Firebase Auth account
named `kingdom-{number}@kingshot-planner-7272e.firebaseapp.com`. The site owner (`ADMIN_EMAIL`) is an admin of every kingdom.
To reset a lost key, delete that kingdom's account in Firebase Authentication; its leaders can then set the kingdom up again
with a new key (its data is kept).

## Kingdom list bot

A GitHub Actions job (`.github/workflows/kingdoms.yml`, daily at 01:17 UTC, or **Actions → Update kingdom list → Run workflow**) runs `scripts/update_kingdoms.py`. It reads the public kingdom age tracker on kingshot.net and updates `kingdoms.json`: the newest kingdom, plus each new kingdom's first castle battle (day 54). The site opens a kingdom the day after that; older kingdoms are open right away.

## Real server layer

The map's **Real server** box shows every player's city in a kingdom (from the [MightPulse](https://mightpulse.com) API) and stops you building on top of them. `scripts/update_live.py` runs every 6 hours (`.github/workflows/live.yml`) and writes `live/{kingdom}.json` for kingdom 1630 and every kingdom set up on the site. It needs a MightPulse API key in the repository secret `MIGHTPULSE_API_KEY` (the key is never put in the website). Banners and HQs aren't in the API; the box links to MightPulse's live map for those.

## Features

- **Account check**: players set a mood (emoji + title) picked for their player ID and upload a profile screenshot; Gemini AI checks the mood and player ID.
- **AI auto-fill**: speedups, True Gold and Dust are read from the players' screenshots.
- **Pick days and times**: up to 3 main times per day plus optional flexible times, with live rankings showing who else wants each time.
- **Change times or opt out** after signing up (unlocked by the mood check).
- **Admin**: approve / decline / remove, rankings by speedups + True Gold + Dust, times by day, schedule with auto-assign, CSV export.
- **Alliance map** (`map.html`, free for everyone): the real 1200×1200 kingdom map (terrain, structures, no-build zones; data from the community ksmapper dataset in `map-data.js`). Place HQs (3×3, territory 6 tiles out), banners, cities and traps, build hives in one click, move whole selections, and seat any kingdom's sign-ups on cities. Each person has their own map: saved in the browser, and in Firestore `users/{uid}/maps/main` when signed in with an email. Maps can also be downloaded / opened as files.
- **Swordland Showdown planner** (`swordland.html`, free for everyone): the 16×16 event arena (top-down grid, or a diamond "game view") with the real structures (Swordshrine, 2 Sanctums, 4 Abbeys, Bell Tower, Royal Stables, Hall of Reformation, Mercenary Camp, ruins) and both starts. Build a roster (30 + 10 subs, roles, power, squads), place players on the map, and plan each phase (0–15, 15–20, 20–60 min) separately: building plans + notes, attack/defend/rally/Undercellar markers and route arrows, with a points-per-minute total. Copy the plan for Discord; saved in the browser and as a file.

Database security lives in `firestore.rules` (republish it in the Firebase console after changes). Firebase settings are in `firebase-config.js`.

Not affiliated with or endorsed by Century Games.
