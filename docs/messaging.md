# WhatsApp and Telegram Connector

The messaging connector exposes one webhook per provider and requires no
messaging SDK dependency. Outbound delivery uses Telegram Bot API or WhatsApp
Cloud API.

## Environment variables

```text
TELEGRAM_BOT_TOKEN=<bot token>
TELEGRAM_WEBHOOK_SECRET=<optional webhook secret>
WHATSAPP_ACCESS_TOKEN=<Meta access token>
WHATSAPP_PHONE_NUMBER_ID=<WhatsApp phone number ID>
WHATSAPP_APP_SECRET=<optional webhook signature secret>
WHATSAPP_VERIFY_TOKEN=<Meta webhook verification token>
```

Configure Telegram at:

```text
POST /api/messaging/telegram/webhook
```

Configure WhatsApp at:

```text
GET|POST /api/messaging/whatsapp/webhook
```

## Candidate linking

Authenticated API clients can link a candidate with a Telegram chat ID or
WhatsApp phone number:

```text
POST /api/messaging/link
{"candidate_id":"CAND-001","provider":"telegram","external_id":"123456"}
```

Supported providers are `telegram` and `whatsapp`.

## Commands

Linked candidates can send `offres`, `matching`, `entretien`, or `aide`.
Webhook actions are written to `messaging_action_log`.

## Alerts

Authenticated clients can trigger an alert for every active subscription linked
to a candidate:

```text
POST /api/messaging/alert
{"candidate_id":"CAND-001"}
```

## Personalized job alerts

Configure a candidate and run matching alerts through:

```text
PUT /api/job-alerts/preferences
POST /api/job-alerts/preview
POST /api/job-alerts/run
GET /api/job-alerts/history
POST /api/job-alerts/action
```

The alert runner excludes saved dismissals and records only newly delivered
matches. The `saved`, `ignored`, and `dismissed` actions are available through
the action API.
