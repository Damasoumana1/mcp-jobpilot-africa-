# Architecture

## Overview

The MVP is a local MCP server that exposes tools for job discovery and application tracking. It uses SQLite as the local data layer, with service modules for the business logic and tools for the MCP interface.

## Layers

1. MCP tools layer
   - Exposes the operations available to the AI agent
2. Service layer
   - Contains job search, semantic and weighted matching, application logic,
     interview preparation and WhatsApp/Telegram messaging logic
3. Database layer
   - Manages local SQLite access and schema initialization
4. Data files
   - Stores demo data for local validation

## Messaging integration

The messaging service stores candidate subscriptions and action logs in SQLite.
Telegram and WhatsApp webhooks validate provider requests, resolve the linked
candidate, interpret career commands and send responses through the provider API.

Main API routes:

- `POST /api/messaging/link`
- `POST /api/messaging/unlink`
- `GET /api/messaging/subscriptions`
- `POST /api/messaging/alert`
- `POST /api/messaging/telegram/webhook`
- `GET|POST /api/messaging/whatsapp/webhook`

Credential and webhook details are documented in [messaging.md](messaging.md).

## Main flows

- Search jobs
- Read one job
- Match candidate and job
- Create/update application status
- Generate interview questions
- Create preparation checklist
