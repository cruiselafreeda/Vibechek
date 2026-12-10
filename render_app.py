import os
import secrets
from threading import Lock
from typing import Annotated

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, StringConstraints

from vibechek.genre_web import resolve

app = FastAPI()
lookup_secret = os.environ["LOOKUP_SECRET"]
lookup_lock = Lock()
TrackText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=250)]


class Track(BaseModel):
    artist: TrackText
    title: TrackText


@app.get("/health")
def health():
    return {"ok": True}


@app.post("/lookup")
def lookup(track: Track, authorization: str = Header(default="")):
    expected = f"Bearer {lookup_secret}".encode()
    if not secrets.compare_digest(authorization.encode(), expected):
        raise HTTPException(status_code=401, detail="Unauthorized")
    if not lookup_lock.acquire(blocking=False):
        raise HTTPException(status_code=429, detail="Lookup already running", headers={"Retry-After": "10"})
    try:
        return resolve(artist=track.artist, title=track.title)
    finally:
        lookup_lock.release()
