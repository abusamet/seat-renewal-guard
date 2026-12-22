import csv, json, sys
from datetime import date
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from seat_renewal_guard.core import audit, load_seats, mask_phone, reminder
from seat_renewal_guard.cli import main
TODAY=date(2026,12,22)
EX=Path(__file__).resolve().parents[1]/"examples"/"seats.csv"
def run():
    seats,cred=load_seats(EX); return seats,audit(seats,TODAY,cred)
def kinds(r): return {f["kind"] for f in r["findings"]}
def test_loads_example():
    seats,_=run(); assert len(seats)==6
def test_duration_days_computes_end():
    seats,_=run(); s=[x for x in seats if x.seat_id=="S-003"][0]; assert str(s.end)=="2026-12-31"
def test_buckets():
    _,r=run(); b=r["summary"]["buckets"]; assert b["expired"]==1 and b["closed"]==1 and b["due_3d"]==1
def test_expired_still_active_flagged():
    _,r=run(); assert "expired_still_active" in kinds(r)
def test_double_sold_seat_flagged():
    _,r=run(); assert "seat_double_sold" in kinds(r)
def test_balance_due_and_outstanding():
    _,r=run(); assert r["summary"]["outstanding_balance_bdt"]==50
def test_renewal_revenue_7d():
    _,r=run(); assert r["summary"]["renewal_revenue_next_7d_bdt"]==300
def test_renewal_queue_sorted():
    _,r=run(); days=[s.days_left(TODAY) for s in r["renewal_queue"]]; assert days==sorted(days)
def test_mask_phone():
    assert mask_phone("01711000001")=="017****001"
def test_reminder_en():
    seats,_=run(); msg=reminder(seats[0],TODAY,"en"); assert "StreamPlus" in msg and "3 day" in msg
def test_reminder_bn():
    seats,_=run(); msg=reminder(seats[2],TODAY,"bn"); assert "বকেয়া" in msg
def test_cli_text(capsys):
    assert main([str(EX),"--today","2026-12-22"])==0
    assert "Renewal queue" in capsys.readouterr().out
def test_cli_strict_exit_2(capsys):
    assert main([str(EX),"--today","2026-12-22","--strict"])==2; capsys.readouterr()
def test_cli_json(capsys):
    main([str(EX),"--today","2026-12-22","--format","json","--messages"])
    data=json.loads(capsys.readouterr().out); assert data["summary"]["active"]==5
    assert "reminder" in data["renewal_queue"][0]
def test_cli_csv(capsys):
    main([str(EX),"--today","2026-12-22","--format","csv"])
    assert capsys.readouterr().out.startswith("seat_id,product")
def _write(tmp_path,rows,header):
    p=tmp_path/"s.csv"
    with p.open("w",newline="") as f:
        wr=csv.DictWriter(f,fieldnames=header); wr.writeheader(); wr.writerows(rows)
    return p
BASE=dict(seat_id="X1",product="P",plan="M",customer_name="A",phone="01711000009",account_id="A1",
 seat_label="Seat 1",account_seats="1",start_date="2026-12-01",end_date="2027-01-01",duration_days="",
 warranty_end="",price_bdt="100",paid_bdt="100",cost_bdt="50",status="active",auto_renew="no",channel="web")
def test_credential_column_flagged_never_echoed(tmp_path,capsys):
    row=dict(BASE,password="hunter2-secret")
    p=_write(tmp_path,[row],list(row))
    assert main([str(p),"--today","2026-12-22"])==0
    out=capsys.readouterr().out
    assert "credential_column_present" in out and "hunter2-secret" not in out
def test_over_capacity(tmp_path):
    rows=[dict(BASE,seat_id=f"X{i}",seat_label=f"Seat {i}",phone=f"0171100001{i}") for i in range(3)]
    seats,cred=load_seats(_write(tmp_path,rows,list(BASE)))
    assert "account_over_capacity" in kinds(audit(seats,TODAY,cred))
def test_duplicate_seat_id(tmp_path):
    rows=[dict(BASE),dict(BASE,seat_label="Seat 2",account_seats="2",phone="01711000008")]
    seats,cred=load_seats(_write(tmp_path,rows,list(BASE)))
    assert "duplicate_seat_id" in kinds(audit(seats,TODAY,cred))
def test_overlapping_terms_same_customer(tmp_path):
    rows=[dict(BASE),dict(BASE,seat_id="X2",seat_label="Seat 2",account_seats="2")]
    seats,cred=load_seats(_write(tmp_path,rows,list(BASE)))
    assert "overlapping_terms_same_customer" in kinds(audit(seats,TODAY,cred))
def test_warranty_shorter_than_term(tmp_path):
    seats,cred=load_seats(_write(tmp_path,[dict(BASE,warranty_end="2026-12-15")],list(BASE)))
    assert "warranty_shorter_than_term" in kinds(audit(seats,TODAY,cred))
def test_overpaid_and_bad_dates(tmp_path):
    seats,cred=load_seats(_write(tmp_path,[dict(BASE,paid_bdt="150",end_date="2026-11-01")],list(BASE)))
    k=kinds(audit(seats,TODAY,cred)); assert "overpaid" in k and "end_before_start" in k
def test_missing_phone(tmp_path):
    seats,cred=load_seats(_write(tmp_path,[dict(BASE,phone="")],list(BASE)))
    assert "missing_phone" in kinds(audit(seats,TODAY,cred))
def test_healthy_seat_no_findings(tmp_path):
    seats,cred=load_seats(_write(tmp_path,[dict(BASE)],list(BASE)))
    assert audit(seats,TODAY,cred)["findings"]==[]
