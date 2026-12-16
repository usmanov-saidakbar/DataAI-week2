"""T4: shipment cleaning."""
from __future__ import annotations

import json
import pathlib

import pandas as pd

from .parsing import normalize_phone, parse_amount, parse_date, parse_datetime, parse_weight  # noqa: F401

CLEAN_COLUMNS = ["shipment_id", "customer_phone", "carrier_code", "origin_city", "dest_city", "created_at",
                 "promised_date", "weight_kg", "cost", "currency", "status", "updated_at"]


def load_reference(data_dir) -> tuple[list[dict], dict]:
    """Given: returns (carriers, cities) from carriers.json and cities.json."""
    d = pathlib.Path(data_dir)
    carriers = json.loads((d / "carriers.json").read_text(encoding="utf-8"))["carriers"]
    cities = json.loads((d / "cities.json").read_text(encoding="utf-8"))
    return carriers, cities


def read_shipments(path) -> pd.DataFrame:
    """Given: every column as a string, empty cells as "" (not NaN)."""
    return pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8")


def clean_shipments(raw: pd.DataFrame, carriers: list[dict], cities: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    """T4. Returns (clean, rejects). See TASKS.md for the exact rules, columns and order."""
    # missing id is none or empty should be dropped
    raw['shipment_id'] = raw['shipment_id'].str.strip()
    raw['shipment_id'] = raw['shipment_id'].replace('',None)
    raw=raw.dropna(subset=['shipment_id'])
    
    #removing dupciaets and keeping only latest ones 
    raw = raw.sort_values(by=['shipment_id','updated_at'])
    
    ##BAD DATE, created at cant be empty or parsed , promised_date can be empty but should be parsed
    def check_created_at(value):
        try:
            return parse_datetime(value=value)
        except ValueError:
            return None
    
    def check_promized_date(value):
        if value.strip()=='':
            return ''
        try:
            return parse_datetime(value=value)
        except:
            return None
    
    def weight_check(value):
        try:
            return parse_weight(value=value)
        except:
            return None

        
    parsed = raw['created_at'].map(check_created_at)
    parsed = parsed['promised_date'].map(check_promized_date)
    bad_date = parsed.isna()
    

