"""T1–T3: parsing helpers. Rules: TASKS.md and DATASET.md."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal
import re
import datetime as dt

def parse_amount(value) -> Decimal | None:
    """T1. A money string (or int/Decimal) -> Decimal with exactly 2 decimals, None if empty, ValueError if invalid."""
    if value is None:
        return None
    if type(value) is int:
        return Decimal(f'{value}.00')
    if isinstance(value,Decimal):
        if not value.is_finite() or value.as_tuple().exponent<-2: # anything else more that 2 decimals needs to be raised valuerror
            raise ValueError('invalid amount given')
        return Decimal(format(value,".2f"))
    if not isinstance(value,str):
        raise ValueError(f'invalid amont {value}')

    text = value.strip().lower()
    if text in {"","-","na","n/a","null","none"}:
        return None

    text = "".join(text.split())
    for currency in ["$", "so'm", "som", "uzs", "usd", "kzt"]:
        text = text.replace(currency,"")

    if re.fullmatch(r"-?[0-9]+([.,][0-9]{1,2})?", text): # this regex code search for minus sign and difgits 
        text = text.replace(",",".")
    #this search for commans and group thousands like 125,000 or 1,23.50 
    elif re.fullmatch(r"-?[0-9]{1,3}(,[0-9]{3})+(\.[0-9]{1,2})?", text):
        text = text.replace(",", "")
    # this searches for dots group thousands 125.000 or 123.123,40
    elif re.fullmatch(r"-?[0-9]{1,3}(\.[0-9]{3})+(,[0-9]{1,2})?", text):
        text = text.replace(".", "").replace(",", ".")
    else:
        raise ValueError(f"Invalid amount {value}")

    return Decimal(format(Decimal(text),'.2f'))


def parse_datetime(value) -> dt.datetime | None:
    """T2. Any supported timestamp -> NAIVE datetime in Tashkent local time (UTC+5). None if empty."""
    tashkent = dt.timezone(dt.timedelta(hours=5)) # tahsknet timezoen

    if value is None or value.strip()=='':
        return None
    
    value = value.strip()
    #ISO formats
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}(:\d{2})?(Z|[+-]\d{2}:\d{2})?", value):
        res = dt.datetime.fromisoformat(value)
        if res.tzinfo:
            return res.astimezone(tashkent).replace(tzinfo=None)
        return res     
    #EUROPEAN and American formats
    formats = [
        "%d.%m.%Y %H:%M",
        "%d.%m.%Y %H:%M:%S",
        "%m/%d/%Y %H:%M",
        "%m/%d/%Y %H:%M:%S"
    ]
    for format in formats:
        try:
            parsed = dt.datetime.strptime(value,format)
            if parsed.strftime(format)==value:
                return parsed
        except:
            continue

    #unix timestamp
    if value.isdigit() and 9<=len(value)<=11:
        res=dt.datetime.fromtimestamp(int(value),tashkent)
        return res.replace(tzinfo=None)
    raise ValueError('invalid date')


def parse_date(value) -> dt.date | None:
    """T2. YYYY-MM-DD, DD.MM.YYYY or MM/DD/YYYY -> date. None if empty."""
    formats = ["%Y-%m-%d","%d.%m.%Y",'%m/%d/%Y']
    if value is None or value.strip() == "":
        return None
    value = value.strip()

    for form in formats:
        try:
            parsed=dt.datetime.strptime(value,form).date()
            if parsed.strftime(form)==value:
                return parsed

        except ValueError:
            continue
    raise ValueError('invalid format')


def parse_weight(value) -> float | None:
    """T3. '1.5', '1,5', '2.25 kg', '1500g' -> kilograms rounded to 3 decimals. None if empty."""
    if not value or value.strip()=='':
        return None
    value = value.strip()
    value = value.lower()
    value = value.replace(",", ".")
    if not bool(re.search(r'\d+', value)):
        raise ValueError('wrong weight')
    
    # searches for 100 g and 100g
    if re.search(r'\d+\s*g\b', value):
        res = re.fullmatch(r'(\d+(?:\.\d+)?)\s*g', value)
        return round(float(res.group(1)) / 1000, 3)
    
    # searches for 100kg and 100 kg
    elif re.search(r'\d+\s*kg\b', value):
        res = re.fullmatch(r'(\d+(?:\.\d+)?)\s*kg', value)
        return round(float(res.group(1)),3)

    # if already kg or g without g and kg words just return it 
    try:
        return round(float(value),3)
    except:
        raise ValueError('not matched')


def normalize_phone(value) -> str | None:
    """T3. Any Uzbek phone spelling -> '+998XXXXXXXXX', or None if it isn't a valid Uzbek number."""
    if not value or value.strip()=='':
        return None
    #removing any space
    value = value.replace(' ','')
    value=re.sub(r'\D', '', value)
    if len(value)==9:
        return '+998'+str(value)
    elif len(value) == 10 and value.startswith('8'):
        return '+99' + str(value)
    elif len(value) == 12 and value.startswith('998'):
        return '+' + str(value)
    return None

    

