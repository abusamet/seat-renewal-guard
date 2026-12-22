# SPDX-License-Identifier: MIT
# Author: Abu Samet Ibna Haque
from __future__ import annotations
import argparse, sys
from datetime import date
from .core import CRITICAL, audit, load_seats
from .report import render_csv, render_json, render_text

def main(argv=None):
    p=argparse.ArgumentParser(prog="seat-renewal-guard",description="Audit a subscription seat/renewal ledger CSV (offline, no credentials).")
    p.add_argument("csv",help="ledger CSV path")
    p.add_argument("--today",default=date.today().isoformat(),help="audit date YYYY-MM-DD")
    p.add_argument("--lang",choices=["en","bn"],default="en")
    p.add_argument("--format",choices=["text","json","csv"],default="text")
    p.add_argument("--messages",action="store_true",help="include EN/BN renewal reminder drafts")
    p.add_argument("--strict",action="store_true",help="exit 2 if any critical finding exists")
    a=p.parse_args(argv)
    today=date.fromisoformat(a.today)
    seats,cred=load_seats(a.csv)
    result=audit(seats,today,cred)
    out={"text":lambda:render_text(result,today,a.lang,a.messages),
         "json":lambda:render_json(result,today,a.lang,a.messages),
         "csv":lambda:render_csv(result,today)}[a.format]()
    print(out)
    if a.strict and any(f["kind"] in CRITICAL for f in result["findings"]): return 2
    return 0
if __name__=="__main__": sys.exit(main())
