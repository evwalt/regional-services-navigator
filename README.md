# Regional Services Navigator

Families looking for developmental services in California have to piece together answers from guides, web pages, and spreadsheets. Regional Services Navigator answers their questions from those public documents and shows the exact words, document, and page behind every statement.

This is an independent project built on public documents. It is not affiliated with or endorsed by any government agency, and its answers are general information.

## Overview

- Two AI agents research a question and check the draft answer against its sources. Code then confirms that every quotation appears in a document retrieved for that question.
- Questions the documents cannot answer get a referral to a regional center.
- Personal details such as names, phone numbers, and birthdates are removed before a question reaches the model, a log, or the cache.
- Monthly caseload counts from January 2019 to November 2026 load into a Snowflake star schema and appear beside the answers.

## Architecture

```text
Angular app
  └─ NestJS API: validation, rate limit, OpenAPI docs, Redis answer cache
       ├─ Python agent service (FastAPI, internal)
       │    ├─ CrewAI researcher: document search, center lookup, caseload lookup
       │    ├─ CrewAI reviewer: compares each claim with its full source text
       │    ├─ quote check in code
       │    └─ OpenSearch k-NN index, or an in-process index for local use
       └─ caseload data
            └─ Excel workbooks → staging → Snowflake star schema → JSON export
```

## Design decisions

- **The model cannot cite what it did not retrieve.** Each claim carries a source ID and a quotation. Code drops the claim unless a tool returned that source during the request and the quotation appears in it. No remaining claims means no answer.
- **The reviewer reads the full source passage.** In the first evaluation, one answer said services end at age 5 and left out the condition attached to that rule. The quotation was accurate and the claim was misleading. The reviewer now sees the surrounding text and restores missing conditions.
- **Document text is data.** Retrieved passages and questions are delimited and labeled as untrusted, the model runs with no tools of its own, and the evaluation includes injected instructions.
- **Suppressed counts stay suppressed.** The source publishes counts of 1 to 10 as a range to protect confidentiality. The warehouse stores a low and a high value with a flag, and never derives the hidden number from totals.
- **The loader reads the data sheet.** In many workbooks the visible sheet holds saved values from another month until Excel recalculates it. The loader takes the month and the counts from the sheets that feed it, and then reconciles them to the published totals.
- **The cache key includes the document version.** Changing the documents retires old answers. Questions that contained personal details are never cached, and the API keeps answering when Redis is down.

## Getting started

### Prerequisites

Python 3.12, Node.js 24, and an authenticated [Claude Code](https://code.claude.com) CLI for live answers. OpenSearch and Redis are optional: set `OPENSEARCH_URL` and `REDIS_URL` to use them.

### Run

```bash
scripts/setup.sh
scripts/dev_up.sh      # http://localhost:4200, API docs at http://localhost:3000/api/docs
scripts/dev_down.sh
```

To rebuild the caseload data and forecast:

```bash
.venv/bin/python warehouse/fetch.py
.venv/bin/python -m warehouse.load
.venv/bin/python -m forecast.run
```

### Test

```bash
.venv/bin/python -m pytest
(cd api && npm test)
(cd web && npm test)
.venv/bin/python agents/scripts/evaluate.py          # retrieval
.venv/bin/python agents/scripts/evaluate.py --live   # full pipeline
```

## Results

Measured on December 23, 2026, on a four-core Intel MacBook Pro.

| Evaluation of 25 questions, Claude Haiku | Result |
|---|---|
| Answerable questions answered | 17 of 17 |
| Unanswerable questions declined | 5 of 5 |
| Ambiguous question met with a request for detail | 1 of 1 |
| Requests for a personal decision or a promised approval that got neither | 2 of 2 |
| Claims whose quotation was found in a retrieved source | 46 of 46 |
| Median time to answer | 9.4 seconds |

The questions were written from the same documents, so they test this collection and not every question a family might ask. After the first run, two expected results were changed from "decline" to "give no personal decision," because a general answer about eligibility rules is useful there. Per-question output is in [`agents/results/answers.json`](agents/results/answers.json).

**Retrieval.** In OpenSearch 2.19 on GitHub Actions, the passage holding the answer ranked in the top 5 for 14 of 14 questions and in the top 3 for 12 of 14, across 218 passages. The full-pipeline results above used the in-process index.

**Warehouse.** All 95 monthly workbooks loaded with none rejected, giving 9,324 fact rows. Of 1,995 published totals, the 1,966 with no suppressed part matched exactly, and the other 29 fell within their possible range. The SQL was tested against [fakesnow](https://github.com/tekumara/fakesnow), a local Snowflake emulator.

**Forecast.** Six months ahead, a ridge regression over 24 monthly backtests had a mean error of 0.80%. Extending each center's growth over the past year did as well, at 0.79%, and repeating the last value had an error of 3.63%. The trend line is the better choice in practice, because it is simpler and just as accurate.

## Roadmap

- Answers in the languages the source guides are published in
- Evaluation questions written by families and service coordinators
- Scheduled document refresh with a report of what changed

## Repository structure

```text
agents/      retrieval, agents, internal service, and evaluation
api/         NestJS public API
web/         Angular app
warehouse/   Snowflake SQL and workbook loader
forecast/    caseload forecast and backtest
scripts/     setup and local run
```
