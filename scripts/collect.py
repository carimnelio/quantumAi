import json, urllib.request, datetime, pathlib, math
out=pathlib.Path("data")
out.mkdir(exist_ok=True)
report={}
for asset in ("BTC","ETH","SOL"):
    try:
        req=urllib.request.Request("https://api.kraken.com/0/public/OHLC?pair="+asset+"EUR&interval=1440",headers={"User-Agent":"QuantAI research"})
        with urllib.request.urlopen(req,timeout=30) as response:
            payload=json.load(response)
        if payload["error"]: raise ValueError(str(payload["error"]))
        result=payload["result"]
        key=next(k for k in result if k!="last")
        rows=[{"date":datetime.datetime.fromtimestamp(x[0],datetime.timezone.utc).date().isoformat(),"close":float(x[4])} for x in result[key][:-1]]
        if len(rows)<32 or any(not math.isfinite(x["close"]) or x["close"]<=0 for x in rows): raise ValueError("Invalid history")
        (out/(asset+".json")).write_text(json.dumps({"source":"Kraken","currency":"EUR","rows":rows},allow_nan=False))
        report[asset]={"status":"ok","last":rows[-1]["date"],"count":len(rows)}
    except Exception as e:
        report[asset]={"status":"error","message":str(e)}
(out/"status.json").write_text(json.dumps({"updated":datetime.datetime.now(datetime.timezone.utc).isoformat(),"assets":report},indent=2))
