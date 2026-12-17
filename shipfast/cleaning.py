"""T4: shipment cleaning."""
from __future__ import annotations

import json
import pathlib
import numpy as np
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
    raw = raw.copy()
    raw['row'] = range(1,len(raw)+1)
    raw['shipment_id'] = raw['shipment_id'].str.strip()

    missing_id = raw["shipment_id"] == ""


    missing_rejects = raw.loc[missing_id,['row','shipment_id']].copy()
    missing_rejects['reason'] = "MISSING_ID"
    
    raw = raw.loc[~missing_id].copy()
    raw=raw.dropna(subset=['shipment_id'])
    
    #removing dupciaets and keeping only latest ones 
    raw = raw.sort_values(by=['shipment_id','updated_at','row'])
    raw = raw.drop_duplicates(subset=['shipment_id'],keep='last')
    
    ##BAD DATE, created at cant be empty or parsed , promised_date can be empty but should be parsed
    def bad_dates(created_at,promised_at):
        try:
            if parse_datetime(created_at) is None:
                return None
            if not promised_at.strip() == '':
                parse_date(promised_at)
            return 'not bad'
        except ValueError:
            return None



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
    def cost_check(value):
        try:
            return parse_amount(value)
        except ValueError:
            return None

    def check_carrier_code(value):
        value = value.strip().upper()
        for carrier in carriers:
            if value == carrier['code']:
                return 'Exist'
        return None
    def normalize_status(value):
        value = value.strip().lower()
        value=value.replace('-','_').replace(' ','_')
        if value=='canceled':
            return 'cancelled'
        return value
    def phone_check(value):
        try:
            return normalize_phone(value)
        except ValueError:
            return None

    #BAD DATE
    parsed = raw[['created_at','promised_date']].apply(
        lambda raw: bad_dates(raw['created_at'],raw['promised_date']),
        axis=1
        )
    bad_date_loc = parsed.isna()
    bad_date = raw.loc[bad_date_loc,['row', 'shipment_id']].copy()
    bad_date['reason'] = 'BAD_DATE'

    raw = raw.loc[~bad_date_loc].copy()

    #BAD WEIGHT
    parsed = raw['weight_kg'].map(weight_check)
    bad_weight_loc = parsed.isna() | (parsed<=0)
    bad_weight = raw.loc[bad_weight_loc,['row', 'shipment_id']].copy()
    bad_weight['reason'] = 'BAD_WEIGHT'

    raw = raw.loc[~bad_weight_loc].copy()

    #BAD COST
    parsed = raw['cost'].map(cost_check)
    bad_cost_loc = parsed.isna() | (parsed <= 0)
    bad_cost = raw.loc[bad_cost_loc,['row', 'shipment_id']].copy()
    bad_cost['reason'] = 'BAD_COST'

    raw = raw.loc[~bad_cost_loc].copy()

    # UNKNOWN_CARRIER` | the carrier code isn't in carriers.json
    parsed = raw['carrier_code'].map(check_carrier_code)
    unknown_carrier_code_loc = parsed.isna()
    unknown_carrier = raw.loc[unknown_carrier_code_loc,['row', 'shipment_id']].copy()
    unknown_carrier['reason'] = 'UNKNOWN_CARRIER'

    raw = raw.loc[~unknown_carrier_code_loc].copy()

    # UNKNOWN_CITY
    city_lookup = {}
    for name, aliases in cities.items():
        for spelling in [name, *aliases]:
            city_lookup[spelling.strip().casefold()] = name

    origin = raw["origin_city"].str.strip().str.casefold()
    destination = raw["dest_city"].str.strip().str.casefold()
    unknown_city_loc = ~origin.isin(city_lookup) | ~destination.isin(city_lookup)
    unknown_city = raw.loc[unknown_city_loc, ["row", "shipment_id"]].copy()
    unknown_city["reason"] = "UNKNOWN_CITY"
    raw = raw.loc[~unknown_city_loc].copy()

    # BAD_STATUS
    valid_statuses = {"created", "in_transit", "delivered", "cancelled", "lost"}
    parsed = raw["status"].map(normalize_status)
    status_loc = ~parsed.isin(valid_statuses)
    bad_status = raw.loc[status_loc, ["row", "shipment_id"]].copy()
    bad_status["reason"] = "BAD_STATUS"
    raw = raw.loc[~status_loc].copy()

    #LETS concat them all
    rejects = pd.concat([
        missing_rejects, bad_date, bad_weight, bad_cost,
        unknown_carrier, unknown_city, bad_status
    ])

    rejects = rejects.sort_values("row").reset_index(drop=True)

    #clean
    clean = raw.copy()
    clean['customer_phone'] = clean['customer_phone'].map(phone_check)

    clean["created_at"] = clean["created_at"].map(parse_datetime)
    clean["updated_at"] = clean["updated_at"].map(parse_datetime)
    clean["promised_date"] = clean["promised_date"].map(parse_date)
    
    clean['weight_kg'] = clean['weight_kg'].map(weight_check)
    clean['cost'] = clean['cost'].map(parse_amount)
    clean['carrier_code'] = clean['carrier_code'].str.strip().str.upper()
    clean['currency'] = clean['currency'].str.strip().str.upper()
    clean['status'] = clean['status'].map(normalize_status)
    clean['origin_city'] = clean['origin_city'].str.strip().str.casefold().map(city_lookup)
    clean['dest_city'] = clean['dest_city'].str.strip().str.casefold().map(city_lookup)
    clean = clean[CLEAN_COLUMNS].sort_values('shipment_id').reset_index(drop=True)
    return clean, rejects    





