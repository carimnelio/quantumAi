import json, pathlib, datetime, statistics, math
p=pathlib.Path("data")
file=p/"portfolio.json"
status=json.loads((p/"status.json").read_text())
s=json.loads(file.read_text()) if file.exists() else {"cash":5000.0,"positions":{},"trades":[],"last_date":None,"peak":5000.0,"equity":5000.0,"blocked":False,"history":[]}
assets=("BTC","ETH","SOL")
try:
    if any(status["assets"].get(a,{}).get("status")!="ok" for a in assets): raise ValueError("Incomplete collection")
    rows={a:json.loads((p/(a+".json")).read_text())["rows"] for a in assets}
    dates={r[-1]["date"] for r in rows.values()}
    if len(dates)!=1: raise ValueError("Unaligned closes")
    day=dates.pop()
    today=datetime.datetime.now(datetime.timezone.utc).date()
    if (today-datetime.date.fromisoformat(day)).days!=1: raise ValueError("Stale closes")
    if s["last_date"] and day<=s["last_date"]: raise ValueError("No new close")
    prices={a:r[-1]["close"] for a,r in rows.items()}
    if any(not math.isfinite(v) or v<=0 for v in prices.values()): raise ValueError("Invalid price")
    fee=.0015
    eq=s["cash"]+sum(v["qty"]*prices[a] for a,v in s["positions"].items())
    daily=s["equity"]-eq>=100
    s["blocked"]=s["blocked"] or s["peak"]-eq>=500
    signals={a:statistics.mean([x["close"] for x in r[-11:-1]])>statistics.mean([x["close"] for x in r[-31:-1]]) for a,r in rows.items()}
    for a in list(s["positions"]):
        v=s["positions"][a]; price=prices[a]
        if not signals[a] or price<=v["entry"]*.9 or daily or s["blocked"]:
            proceeds=v["qty"]*price*(1-fee); s["cash"]+=proceeds
            s["trades"].append({"date":day,"asset":a,"side":"SELL","price":price,"amount":round(proceeds,2),"pnl":round(proceeds-v["cost"],2)})
            del s["positions"][a]
    if False:  # New entries paused pending unified EUR ledger and risk gate
        for a in assets:
            if signals[a] and a not in s["positions"] and s["cash"]>=240:
                price=prices[a]; qty=240/(price*(1+fee)); s["cash"]-=240
                s["positions"][a]={"qty":qty,"entry":price,"cost":240}
                s["trades"].append({"date":day,"asset":a,"side":"BUY","price":price,"amount":240})
    s["equity"]=s["cash"]+sum(v["qty"]*prices[a] for a,v in s["positions"].items())
    s["peak"]=max(s["peak"],s["equity"]); s["last_date"]=day
    s["history"].append({"date":day,"equity":round(s["equity"],2)})
    s["status"]="ok"
except Exception as e:
    s["status"]=str(e)
s["checked"]=datetime.datetime.now(datetime.timezone.utc).isoformat()
file.write_text(json.dumps(s,indent=2,allow_nan=False))
