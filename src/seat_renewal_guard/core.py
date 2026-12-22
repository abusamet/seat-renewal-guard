# SPDX-License-Identifier: MIT
# Author: Abu Samet Ibna Haque
"""Offline seat & renewal ledger audit for small digital-subscription sellers and teams.

No credentials are accepted or stored: columns that look like passwords, PINs or
OTPs are flagged and their values are never read into a report.
"""
from __future__ import annotations
import csv, re
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path

CREDENTIAL_COLUMNS = {"password","passwd","pin","otp","secret","token","login_password","account_password"}
ACTIVE = {"active","trial","grace"}
CLOSED = {"cancelled","canceled","refunded","replaced","closed"}

def _num(v):
    try: return float(str(v).replace(",","").replace("tk","").strip() or 0)
    except ValueError: return 0.0

def _date(v):
    v=str(v or "").strip()
    if not v: return None
    try: return date.fromisoformat(v[:10])
    except ValueError: return None

def mask_phone(p):
    d=re.sub(r"\D","",str(p or ""))
    if len(d)>=7: return d[:3]+"****"+d[-3:]
    return "***" if d else ""

@dataclass
class Seat:
    seat_id:str; product:str; plan:str; customer:str; phone:str
    account_id:str; seat_label:str; account_seats:int
    start:date|None; end:date|None; warranty_end:date|None
    price:float; paid:float; cost:float; status:str; auto_renew:bool; channel:str
    issues:list=field(default_factory=list)
    @property
    def is_active(self): return self.status in ACTIVE
    @property
    def balance(self): return round(self.price-self.paid,2)
    def days_left(self,today): return None if self.end is None else (self.end-today).days
    def bucket(self,today):
        if self.status in CLOSED: return "closed"
        d=self.days_left(today)
        if d is None: return "unknown_end"
        if d<0: return "expired"
        if d==0: return "expires_today"
        if d<=3: return "due_3d"
        if d<=7: return "due_7d"
        if d<=30: return "due_30d"
        return "healthy"

def load_seats(path):
    rows=list(csv.DictReader(Path(path).open(encoding="utf-8-sig",newline="")))
    cred_cols=[]
    if rows:
        cred_cols=[c for c in rows[0] if c and c.strip().lower() in CREDENTIAL_COLUMNS]
    seats=[]
    for i,r in enumerate(rows,1):
        g=lambda k:(r.get(k) or "").strip()
        start=_date(g("start_date")); end=_date(g("end_date"))
        dur=int(_num(g("duration_days"))) if g("duration_days") else 0
        if end is None and start and dur: end=start+timedelta(days=dur)
        s=Seat(g("seat_id") or f"row-{i}",g("product"),g("plan"),g("customer_name"),g("phone"),
               g("account_id"),g("seat_label"),int(_num(g("account_seats"))),
               start,end,_date(g("warranty_end")),_num(g("price_bdt")),_num(g("paid_bdt")),
               _num(g("cost_bdt")),(g("status") or "active").lower(),
               g("auto_renew").lower() in {"yes","y","true","1"},g("channel"))
        if not s.product: s.issues.append("missing_product")
        if not s.phone: s.issues.append("missing_phone")
        if s.start is None: s.issues.append("missing_or_bad_start_date")
        if s.end is None: s.issues.append("missing_or_bad_end_date")
        if s.start and s.end and s.end<s.start: s.issues.append("end_before_start")
        if s.price<0 or s.paid<0 or s.cost<0: s.issues.append("negative_money")
        if s.balance<0: s.issues.append("overpaid")
        if s.is_active and s.balance>0: s.issues.append("balance_due")
        seats.append(s)
    return seats,cred_cols

def audit(seats,today,cred_cols=()):
    findings=[]
    def add(kind,seat,detail): findings.append({"kind":kind,"seat_id":seat.seat_id if seat else "","detail":detail})
    for c in cred_cols:
        add("credential_column_present",None,f"Column '{c}' looks like a credential. Remove it; never store passwords/PINs/OTPs in a ledger.")
    seen={}
    for s in seats:
        if s.seat_id in seen: add("duplicate_seat_id",s,f"seat_id also used by row for {seen[s.seat_id]}")
        seen[s.seat_id]=s.customer
        for iss in s.issues: add(iss,s,iss.replace("_"," "))
        b=s.bucket(today)
        if s.is_active and b=="expired": add("expired_still_active",s,f"ended {s.end}, still marked {s.status}")
        if s.warranty_end and s.end and s.warranty_end<s.end and s.is_active:
            add("warranty_shorter_than_term",s,f"warranty ends {s.warranty_end} before term end {s.end}")
    # duplicate active seat label within an account = same seat sold twice
    by_label=defaultdict(list)
    for s in seats:
        if s.is_active and s.account_id and s.seat_label: by_label[(s.account_id,s.seat_label.lower())].append(s)
    for (acc,label),group in by_label.items():
        if len(group)>1:
            for s in group: add("seat_double_sold",s,f"account {acc} seat '{label}' has {len(group)} active holders")
    # over-capacity accounts
    by_acc=defaultdict(list)
    for s in seats:
        if s.is_active and s.account_id: by_acc[s.account_id].append(s)
    for acc,group in by_acc.items():
        cap=max((s.account_seats for s in group),default=0)
        if cap and len(group)>cap:
            for s in group: add("account_over_capacity",s,f"account {acc}: {len(group)} active seats > capacity {cap}")
    # same customer+product overlapping active terms (possible double charge)
    by_cp=defaultdict(list)
    for s in seats:
        if s.is_active and s.phone: by_cp[(re.sub(r"\D","",s.phone)[-11:],s.product.lower())].append(s)
    for key,group in by_cp.items():
        if len(group)>1:
            gs=sorted(group,key=lambda x:x.start or today)
            for a,b in zip(gs,gs[1:]):
                if a.end and b.start and b.start<=a.end:
                    add("overlapping_terms_same_customer",b,f"overlaps {a.seat_id} for same phone+product")
    buckets=defaultdict(int)
    for s in seats: buckets[s.bucket(today)]+=1
    active=[s for s in seats if s.is_active]
    def rev_within(days):
        return round(sum(s.price for s in active if s.days_left(today) is not None and 0<=s.days_left(today)<=days),2)
    summary={
        "today":today.isoformat(),"seats":len(seats),"active":len(active),
        "buckets":dict(sorted(buckets.items())),
        "renewal_revenue_next_7d_bdt":rev_within(7),
        "renewal_revenue_next_30d_bdt":rev_within(30),
        "outstanding_balance_bdt":round(sum(max(s.balance,0) for s in active),2),
        "collected_bdt":round(sum(s.paid for s in seats),2),
        "active_margin_bdt":round(sum(s.price-s.cost for s in active),2),
        "auto_renew_active":sum(1 for s in active if s.auto_renew),
        "findings":len(findings),
    }
    queue=sorted([s for s in active if s.days_left(today) is not None and s.days_left(today)<=30],
                 key=lambda s:s.days_left(today))
    return {"summary":summary,"findings":findings,"renewal_queue":queue}

CRITICAL={"credential_column_present","seat_double_sold","account_over_capacity","expired_still_active","duplicate_seat_id"}

def reminder(s,today,lang="en"):
    d=s.days_left(today)
    if lang=="bn":
        when="আজই শেষ হচ্ছে" if d==0 else (f"{abs(d)} দিন আগে শেষ হয়েছে" if d is not None and d<0 else f"আর {d} দিন বাকি")
        bal=f" বকেয়া ৳{s.balance:,.0f}।" if s.balance>0 else ""
        return f"আসসালামু আলাইকুম {s.customer}, আপনার {s.product} ({s.plan}) সাবস্ক্রিপশন {when} ({s.end})।{bal} রিনিউ করতে চাইলে জানাবেন, একই প্রোফাইলেই চালু রাখা যাবে।"
    when="expires today" if d==0 else (f"expired {abs(d)} day(s) ago" if d is not None and d<0 else f"has {d} day(s) left")
    bal=f" Outstanding balance: Tk {s.balance:,.0f}." if s.balance>0 else ""
    return f"Hello {s.customer}, your {s.product} ({s.plan}) subscription {when} ({s.end}).{bal} Reply to renew and keep the same profile."
