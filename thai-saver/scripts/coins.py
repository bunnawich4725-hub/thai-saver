# -*- coding: utf-8 -*-
# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
"""A column that says in which currency the money of its row is: 100 THB and 100 USD are never added to 200.

It goes by the headings and the cells, never by the words of the question. A column that was already turned into one currency, and a formula with a rate of exchange, add up as ever."""
import re

from marks import DASH
from words import COUNTED_BY
from worth import COUNTS, QTY, bare

NAMES = {"บาท": r"บาท|฿|บ\.?|thb|baht", "USD": r"ดอลลาร์(?:สหรัฐ(?:ฯ|อเมริกา)?)?|เหรียญ(?:สหรัฐ(?:ฯ)?)?|usd|us\$|\$|(?:us )?dollars?", "JPY": "เยน|jpy|yen|¥", "EUR": "ยูโร|eur|euros?|€", "GBP": "ปอนด์(?:สเตอร์ลิง)?|gbp|£", "CNY": "หยวน|cny|rmb|yuan",
         "SGD": r"ดอลลาร์สิงคโปร์|เหรียญสิงคโปร์|sgd|s\$", "MYR": "ริงกิต|myr", "LAK": "กีบ|lak", "KHR": "เรียล|khr", "MMK": "จ๊าด|mmk", "VND": "ดอง|vnd", "KRW": "วอน|krw", "HKD": r"ดอลลาร์ฮ่องกง|hkd|hk\$", "TWD": "ดอลลาร์ไต้หวัน|twd|ntd", "AUD": r"ดอลลาร์ออสเตรเลีย|aud|a\$", "INR": "รูปี|inr", "CHF": "ฟรังก์(?:สวิส)?|chf", "IDR": "รูเปีย(?:ห์)?|idr"}
SAYS = re.compile(r"(?<!นาม)สกุล\s*เงิน|เงิน\s*สกุล|\b(?:currency|ccy)\b", re.I)  # such a heading may hold a currency nobody listed
RATE = re.compile(r"อัตรา|เรท|\brate\b|exchange", re.I)
OWN = re.compile(r"บาท|฿|ดอลลาร์|เยน|ยูโร|หยวน|(?<![a-z])(?:thb|usd|jpy|eur|cny|gbp|sgd|baht)(?![a-z])", re.I)  # a heading with its own currency
CASH = re.compile(r"ราคา|ทุน|เงิน|มูลค่า|งบ|กำไร|^ค่า.|ภาษี|ส่วนลด|หนี้|ยอด|ราย(?:ได้|รับ|จ่าย)|price|cost|amount|total|discount|tax|vat|profit|revenue|sales|fee|paid|budget", re.I)
OTHER = re.compile(r"^(?:จำนวน|กี่)?\s*(?:" + COUNTED_BY + r"|ชั่วโมง)|คะแนน|อายุ|%|ร้อยละ|เปอร์เซ็?น|สัดส่วน|รหัส|ลำดับ|^ที่$|เลขที่|เบอร์|โทร|น้ำหนัก|ระยะ|ขนาด|\b(?:score|rating|percent|year|age|days?|hours?|code|id|no|rank|weight|size)\b", re.I)


def plain(v):
    """One name for every spelling of a currency; the word itself when nobody listed it."""
    k = " ".join(v.split()).lower()
    return "" if k in DASH else next((c for c, some in NAMES.items() if re.fullmatch(some, k)), v.strip().upper())


def columns(t):
    """The columns that say a currency, with more than one in them."""
    if t.coins is None:
        cells = {f: {v for v in set(t.raw[f].values()) if v not in DASH} for f in t.raw if f not in t.calc}
        t.coins = [f for f, c in cells.items() if 1 < len(c) <= 60 and len({plain(v) for v in c}) > 1 and (SAYS.search(f) or all(plain(v) in NAMES for v in c))]
    return t.coins


def money(t, f):
    """Is this column money in the currency of its row?"""
    if RATE.search(f) or not CASH.search(f) and (OTHER.search(f) or QTY.fullmatch(bare(f)) or COUNTS.search(f)):
        return False
    return not OWN.search(f) or not any(g != f and CASH.search(g) and not OWN.search(g) and not RATE.search(g) for g in t.calc)  # ยอด (บาท) beside ยอด: turned into baht


def kinds(t, x, names):
    """{currency: its rows} when the figures of these rows are in more than one, else {}. Rows with none stand under ""."""
    if not x or not columns(t):
        return {}
    used = t.value(x)[1]
    if any(RATE.search(f) for f in used) or not any(money(t, f) for f in used):
        return {}
    by = {}
    for n in names:
        by.setdefault(" / ".join(filter(None, (plain(t.raw[f].get(n, "")) for f in columns(t)))), []).append(n)
    return dict(sorted(by.items(), key=lambda p: (not p[0], -len(p[1]), p[0]))) if sum(map(bool, by)) > 1 else {}


def note(t, x, by):
    return f"CURRENCIES DIFFER: {x} is in {len(by)} currencies, see {', '.join(columns(t))}; they can't be added together, so give each with its currency and no total of all"
