import json, pathlib, math, datetime
p=pathlib.Path("data")
s=json.loads((p/"portfolio.json").read_text())
issues=[]
cash=5000.; held=set(); realized=0.
for t in s["trades"]:
    a=t["asset"]; amount=t["amount"]
    if not math.isfinite(amount) or amount<=0: issues.append("Invalid trade amount")
    if t["side"]=="BUY":
        if a in held: issues.append("Duplicate position "+a)
        held.add(a); cash-=amount
        if amount>240: issues.append("Position cap exceeded")
    elif t["side"]=="SELL":
        if a not in held: issues.append("Sale without position "+a)
        held.discard(a); cash+=amount; realized+=t.get("pnl",0)
    else: issues.append("Unknown trade side")
    if cash<-.01: issues.append("Negative cash")
if abs(cash-s["cash"])>.01+len(s["trades"])*.005: issues.append("Cash reconciliation mismatch")
if held!=set(s["positions"]): issues.append("Position reconciliation mismatch")
if s["cash"]<0 or not math.isfinite(s["equity"]): issues.append("Invalid portfolio balance")
if s["status"]!="ok": issues.append("Portfolio status: "+s["status"])
if s["blocked"]: issues.append("Risk block active")
report={"checked":datetime.datetime.now(datetime.timezone.utc).isoformat(),"issues":issues,"realized":round(realized,2),"unrealized_estimate":round(s["equity"]-5000-realized,2),"drawdown":round(s["peak"]-s["equity"],2),"trades":len(s["trades"])}
(p/"audit.json").write_text(json.dumps(report,indent=2,allow_nan=False))
