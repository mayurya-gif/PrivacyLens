# PrivacyLens — Feature Guide

PrivacyLens helps you understand how iOS apps handle your data, spot risks, and take action. This guide shows **where each feature lives** in the app and **what’s free vs. paid**.

---

## Plans at a glance

| | **Free** | **PrivacyLens Pro** | **Pro Family** |
|---|:---:|:---:|:---:|
| App privacy grades | ✓ Unlimited | ✓ | ✓ |
| Daily app analyses | 5 per day | Unlimited | Unlimited |
| Watchlist apps | Up to 5 | Unlimited | Unlimited |
| Top signals per app | 3 | All (~20) | All |
| Privacy health score | Preview (blurred) | Full | Full |
| Recommendations per app | 1 | All (up to 5) | All |
| Peer comparison | — | ✓ | ✓ |
| Policy change timeline (in-app) | ✓ | ✓ | ✓ |
| Grade-change alerts | — | ✓ | ✓ |
| Breach email monitoring | 1 email | Unlimited | Unlimited |
| GDPR / CCPA letter templates | ✓ | ✓ | ✓ |
| Data broker removal | — | ✓ | ✓ |
| Family safety (COPPA) scan | — | — | ✓ |
| Analysis history | ✓ | ✓ | ✓ |
| Re-analyze apps | ✓ | ✓ | ✓ |

**PrivacyLens Pro** is a subscription (monthly or annual). **Pro Family** adds family safety mode for parents. Upgrade from any paywall screen in the app.

---

## App navigation

The app has **five tabs** at the bottom:

| Tab | Icon | What it’s for |
|-----|------|----------------|
| **Watchlist** | Shield | Apps you’re actively monitoring |
| **History** | Clock | Every app you’ve ever analyzed |
| **Alerts** | Bell | Grade-change notifications (Pro) |
| **Breaches** | Envelope + shield | Dark-web email breach checks |
| **Tools** | Wrench | Data removal & legal rights letters |

Tap any watchlisted app to open its **App detail** screen — most deep-dive features live there.

---

## Watchlist tab

Your home screen for ongoing privacy monitoring.

### Free for everyone
- **Search & analyze apps** — Tap **+**, search the App Store catalog, run a privacy analysis.
- **Watchlist (up to 5 apps on Free)** — See each app’s grade, name, and quick risk pills (“Sells your data”, tracker count).
- **Summary banner** — “Your watchlist” with average grade across watched apps.
- **Pull to refresh** — Updates grades and scores from the server.

### Privacy health score *(Phase 14)*
- **Where:** Card below the summary banner (only appears when you have analyzed apps on your watchlist).
- **Free:** Blurred score ring, risk summary, and tip — tap the card to see upgrade options.
- **Pro:** Full 0–100 score, grade color, top risk, improvement tip, and apps scanned count.

### Limits (Free)
- **5 analyses per day** — Shown in Search when adding apps; upgrade when exhausted.
- **5 watchlist apps max** — Tapping **+** after the limit opens the paywall.

---

## History tab

### Free for everyone
- List of **all apps you’ve analyzed**, newest first.
- Tap any row to open full **App detail** again.
- **Re-analyze** from the detail toolbar (↻) to refresh scores after policy changes.

---

## App detail screen

Open from Watchlist or History. Scroll top to bottom:

| Section | What it does | Free | Pro | Family |
|---------|--------------|:----:|:---:|:------:|
| **Grade ring** | Overall A–F privacy grade | ✓ | ✓ | ✓ |
| **Verdict banner** | Plain-English summary of the grade | ✓ | ✓ | ✓ |
| **Critical alerts** | Urgent signal strip | ✓ | ✓ | ✓ |
| **Score history chart** | Grade trend over time | ✓* | ✓* | ✓* |
| **What this score means** | Collection, sharing, transparency KPIs | ✓ | ✓ | ✓ |
| **How scores are calculated** | Methodology breakdown | ✓ | ✓ | ✓ |
| **What we found** | Threat signals by tier | **3 signals** | **All** | **All** |
| **Family safety** | COPPA / child-privacy flags | — | — | **✓** |
| **What to do** | Actionable recommendations | **1 action** | **All** | **All** |
| **How it compares** | Rank vs. similar apps | — | **✓** | **✓** |
| **Privacy history** | Policy change timeline | ✓ | ✓ | ✓ |
| **Your legal rights** | GDPR / CCPA letter generator | ✓ | ✓ | ✓ |
| **Data types collected** | App Store nutrition label | ✓ | ✓ | ✓ |

\*Chart appears when the app has been analyzed more than once.

### What we found — signals *(Phase 20 gating)*
- **Where:** “WHAT WE FOUND” section with Critical / High / Medium / Informational tiers.
- **Free:** First 3 signals + “See all N signals — Upgrade to Pro”.
- **Pro:** Expandable full signal list with evidence.

### What to do — recommendations *(Phase 15)*
- **Where:** “WHAT TO DO” section on apps with privacy concerns.
- **Free:** One recommendation; may include **Open Settings** (jumps to iOS Privacy settings).
- **Pro:** Up to five prioritized actions — revoke permissions, opt out of tracking, switch apps, delete account, etc.

### How it compares — peer ranking
- **Where:** “HOW IT COMPARES” (only when enough similar apps exist in our database).
- **Pro only** — Hidden on Free.

### Your legal rights
- **Where:** “YOUR LEGAL RIGHTS” → **Create GDPR / CCPA request letter**.
- **Free & Pro:** Pick request type (access, delete, portability, CCPA know/delete/opt-out), enter your name and email, generate and **Share** the letter.

---

## Alerts tab

### Pro only
- Notifications when a **watchlisted app’s letter grade changes** (e.g. B → D).
- **Free:** Upgrade prompt — “Grade change alerts are a Pro feature.”

> **Tip:** Enable push notifications when the app asks on first launch so breach and alert pushes can reach you.

---

## Breaches tab *(Phase 13)*

Monitor whether your email addresses appear in known data breaches (via Have I Been Pwned).

### Where
- **Breaches** tab → **Breach monitor**

### What you can do
1. Tap **+** or **Add email address**.
2. Enter an email — checked against breach databases.
3. View results: breach name, masked email, date, exposed data types, sensitive badge.

| | Free | Pro |
|---|------|-----|
| Emails monitored | **1** | **Unlimited** |
| View existing results | ✓ | ✓ |

**Requires:** Push notifications enabled (device token used to link results to your phone).

---

## Tools tab

### Data broker removal — **Pro only** *(Phase 17)*
- **Where:** Tools → **Data broker removal**
- **What it does:** Starts a scan across 200+ people-search and data-broker sites; tracks sites found vs. removed.
- **Free:** Upgrade screen explaining the feature (~21 hours/year saved vs. manual removal).
- **Pro:** Enrollment form (name, city, state, birth year) and live progress.

### Privacy rights letters — **Free & Pro**
- **Where:** Tools → **Privacy rights letters**
- **What it does:** Same GDPR/CCPA templates as App detail — useful when you know the bundle ID but aren’t on the app’s page.

---

## Push notifications (background features)

These don’t have their own screens but arrive as notifications:

| Notification | Plan | When |
|--------------|------|------|
| **New data breach** | Free & Pro | Email on your breach watchlist appears in a new breach |
| **Weekly privacy digest** | Pro* | Monday summary of policy changes on watched apps |
| **Grade change alert** | Pro | Watched app’s grade changes |

\*Digest is sent server-side for registered devices with apps on the server watchlist.

---

## Upgrading to Pro

Tap **Upgrade**, **View PrivacyLens Pro**, or any gated feature. The paywall shows:

- Unlimited analyses & watchlist
- Grade change alerts
- Full score history
- Dark web breach monitoring (unlimited emails)
- Data broker removal
- GDPR & CCPA rights letters
- Family safety mode (Family plan)

Options: **Subscribe** (monthly), restore purchases, or dismiss with **Not now**.

---

## Quick “where do I find…?” index

| I want to… | Go to… |
|------------|--------|
| Analyze a new app | Watchlist → **+** → Search |
| See my overall privacy posture | Watchlist → **Privacy health** card |
| Check if my email was breached | **Breaches** tab |
| See what an app collects | App detail → **Data types collected** |
| Know what to do about a bad app | App detail → **What to do** |
| Compare an app to rivals | App detail → **How it compares** (Pro) |
| See policy changes over time | App detail → **Privacy history** |
| Request my data under GDPR/CCPA | App detail → **Your legal rights** *or* Tools → **Privacy rights letters** |
| Remove me from broker sites | Tools → **Data broker removal** (Pro) |
| Check child-safety / COPPA risks | App detail → **Family safety** (Family plan) |
| See past analyses | **History** tab |
| Get alerted when grades drop | **Alerts** tab (Pro) |

---

## Web dashboard

PrivacyLens also has a **web dashboard** (for desktop testing) with search, app detail, analysis history, and score methodology. It shares the same backend as the iOS app. Mobile-first features (breach monitor, Tools, paywall) are **iOS-only** today.

---

*Last updated for PrivacyLens Phases 13–20. Limits match the current iOS app; subscription pricing is shown in the App Store at purchase time.*
