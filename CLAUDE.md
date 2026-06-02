# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Dev Environment

**"открой дев"** = поднять docker + БД + `npm run dev` + открыть браузер на localhost.

Rules (always active, no need to repeat):
- All development happens locally only. No cloud, no external services.
- Production is never touched during development.
- After any code change — restart/reload dev server, open the affected page in browser, verify it works.
- `git` is the only deploy mechanism at this stage.

## Commands

- Start DB: `/Applications/Postgres.app/Contents/Versions/16/bin/pg_ctl -D ~/Library/Application\ Support/Postgres/var-16 -l /tmp/postgres.log start`
- Start dev: `npm run dev`
- Open browser: `localhost:3000`
- DB connection: `postgresql://ecograd:ecograd_dev@localhost:5432/ecograd`

## Architecture

_(Fill in when project files are added)_
