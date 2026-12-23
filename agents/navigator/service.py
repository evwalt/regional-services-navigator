"""Internal HTTP endpoint. Only the public API should call it."""

import json
import logging
from functools import lru_cache

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from .crew import Navigator

app = FastAPI(title="Navigator agent service")
log = logging.getLogger("uvicorn.error")


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=500)


@lru_cache(maxsize=1)
def navigator():
    return Navigator()


@app.get("/health")
def health():
    return {"status": "ok", "index_version": navigator().version}


@app.post("/answer")
def answer(body: Question):
    try:
        result, trace = navigator().answer(body.question)
    except Exception as error:
        log.exception("answer failed")
        raise HTTPException(503, "The answer service is unavailable") from error
    log.info(json.dumps(trace))
    return result
