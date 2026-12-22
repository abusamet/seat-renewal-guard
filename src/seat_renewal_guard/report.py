# SPDX-License-Identifier: MIT
# Author: Abu Samet Ibna Haque
from __future__ import annotations
import csv, io, json
from .core import mask_phone, reminder

def render_text(result,today,lang="en",messages=False):
    s=result["summary"]; L=[]
    L.append(f"Seat Renewal Guard — audit for {s['today']}")
    L.append(f"Seats: {s['seats']}  Active: {s['active']}  Auto-renew: {s['auto_renew_active']}")
    L.append("Buckets: "+", ".join(f"{k}={v}" for k,v in s["buckets"].items()))
    L.append(f"Renewal revenue next 7d: Tk {s['renewal_revenue_next_7d_bdt']:,.0f} | next 30d: Tk {s['renewal_revenue_next_30d_bdt']:,.0f}")
    L.append(f"Outstanding balance: Tk {s['outstanding_balance_bdt']:,.0f} | Collected: Tk {s['collected_bdt']:,.0f} | Active margin: Tk {s['active_margin_bdt']:,.0f}")
    L.append("\nRenewal queue (expired or <=30 days):")
    if not result["renewal_queue"]: L.append("  (none)")
    for seat in result["renewal_queue"]:
        L.append(f"  {seat.seat_id} {seat.product} {seat.customer} {mask_phone(seat.phone)} ends {seat.end} ({seat.days_left(today)}d) balance Tk {seat.balance:,.0f}")
    L.append(f"\nFindings ({s['findings']}):")
    if not result["findings"]: L.append("  (none)")
    for f in result["findings"]: L.append(f"  [{f['kind']}] {f['seat_id']} {f['detail']}")
    if messages:
        L.append("\nReminder drafts (review before sending):")
        for seat in result["renewal_queue"]: L.append(f"  {seat.seat_id}: {reminder(seat,today,lang)}")
    return "\n".join(L)

def render_json(result,today,lang="en",messages=False):
    data={"summary":result["summary"],"findings":result["findings"],
          "renewal_queue":[{"seat_id":x.seat_id,"product":x.product,"customer":x.customer,
                            "phone_masked":mask_phone(x.phone),"end_date":str(x.end),
                            "days_left":x.days_left(today),"balance_bdt":x.balance,
                            **({"reminder":reminder(x,today,lang)} if messages else {})}
                           for x in result["renewal_queue"]]}
    return json.dumps(data,ensure_ascii=False,indent=2)

def render_csv(result,today):
    buf=io.StringIO(); wr=csv.writer(buf)
    wr.writerow(["seat_id","product","customer","phone_masked","end_date","days_left","balance_bdt","bucket"])
    for x in result["renewal_queue"]:
        wr.writerow([x.seat_id,x.product,x.customer,mask_phone(x.phone),x.end,x.days_left(today),x.balance,x.bucket(today)])
    return buf.getvalue().strip()
