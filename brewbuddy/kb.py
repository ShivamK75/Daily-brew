"""Loads the knowledge base as a list of entries: {"id", "topic", "text"}."""
import glob

import yaml


def load_entries(folder="kb"):
    entries = []
    for path in sorted(glob.glob(f"{folder}/*.yaml")):
        with open(path, encoding="utf-8") as f:
            entries.extend(yaml.safe_load(f) or [])
    return entries
