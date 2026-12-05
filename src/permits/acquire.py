"""Step 1: get the data from the City of Seattle API (Module 3 Activity 1).

The raw response is saved unchanged with the access date in the file name (a dated snapshot).
If a snapshot already exists, it is reused, so every run gives the same results.
"""
import datetime
import json
import os
import time

import pandas as pd
import requests

from . import config


def get_token():
    """Read the API token from the environment. It is never written in the code or printed."""
    token = os.environ.get(config.TOKEN_ENV)
    if not token:
        raise RuntimeError(f"Set the {config.TOKEN_ENV} environment variable to download new data "
                           f"(or put a saved snapshot in data/raw/).")
    return token


def fetch_page(url, query, page, headers, size=config.PAGE_SIZE, retries=3, wait=5, post=None, sleep=None):
    """Get one page. Waits and tries again on 429 (throttling); stops with an error on other 4xx/5xx."""
    post = post or requests.post
    sleep = sleep or time.sleep
    body = {"query": query, "page": {"pageNumber": page, "pageSize": size}}
    for attempt in range(retries):
        r = post(url, json=body, headers=headers, timeout=60)
        if r.status_code == 429:
            sleep(wait * 2 ** attempt)
            continue
        r.raise_for_status()
        data = r.json()
        if not isinstance(data, list):
            raise ValueError(f"Unexpected response on page {page}: expected a list of records")
        return data
    raise RuntimeError(f"Page {page}: still throttled after {retries} tries")


def fetch_all(dataset_id, query, token, size=config.PAGE_SIZE, post=None, sleep=None):
    """Get every page until an empty or short (last) page."""
    url = config.API_BASE.format(dataset_id=dataset_id)
    headers = {"X-App-Token": token}
    sleep = sleep or time.sleep
    records, page = [], 1
    while True:
        batch = fetch_page(url, query, page, headers, size=size, post=post, sleep=sleep)
        if not batch:
            break
        records.extend(batch)
        if len(batch) < size:
            break
        page += 1
        sleep(1)                      # respect the rate limit
    return records


def latest_snapshot(prefix, folder=config.RAW):
    files = sorted(folder.glob(f"{prefix}*.json"))
    return files[-1] if files else None


def snapshot_date(path):
    return path.stem.split("_")[-1]


def get_snapshot(dataset_id, query, prefix, refresh=False, folder=config.RAW):
    """Return the path of the raw snapshot, downloading a new one only if needed."""
    saved = latest_snapshot(prefix, folder)
    if saved and not refresh:
        return saved
    records = fetch_all(dataset_id, query, get_token())
    path = folder / f"{prefix}{datetime.date.today().isoformat()}.json"
    folder.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        json.dump(records, f)
    return path


def load_snapshot(path, required_fields):
    """Read a raw snapshot and flatten nested fields. Stops if a required field is missing."""
    with open(path) as f:
        records = json.load(f)
    if not records:
        raise ValueError(f"{path.name} has no records")
    df = pd.json_normalize(records)
    missing = set(required_fields) - set(df.columns)
    if missing:
        raise ValueError(f"{path.name} is missing fields: {sorted(missing)}")
    return df
