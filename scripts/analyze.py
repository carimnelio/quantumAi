import json, pathlib, datetime, statistics
p=pathlib.Path("data")
status=json.loads((p/"status.json").read_text())
def simulate(prices,kind,start,end):
    cash=5000.; q=0.; entry=0.; peak=5000.; prev=5000.; dd=0.; blocked=False; n=0; fee=.0015
    bq=250/(prices[start]*(1+fee))
    for i in range(start,end):
        j=i-1; price=prices[i]; eq=cash+q*price
        blocked=blocked or peak-eq>=500
        daily=prev-eq>=100
        if kind=="MA10/30": want=statistics.mean(prices[j-9:j+1])>statistics.mean(prices[j-29:j+1])
        elif kind=="Trend20": want=prices[j]>statistics.mean(prices[j-19:j+1])
        else:
            changes=[prices[k]-prices[k-1] for k in range(j-13,j+1)]
            g=sum(max(x,0) for x in changes); l=sum(max(-x,0) for x in changes)
            r=100-100/(1+g/l) if l else (100 if g else 50)
            want=r<(65 if q else 30)
        if q and (not want or price<=entry*.9 or blocked or daily):
            cash+=q*price*(1-fee); q=0; n+=1
        elif not q and want and not blocked and not daily and cash>=250:
            q=250/(price*(1+fee)); cash-=250; entry=price; n+=1
        eq=cash+q*price; peak=max(peak,eq); dd=max(dd,peak-eq); prev=eq
    return dict(strategy=kind,equity=round(eq,2),return_pct=round((eq/5000-1)*100,3),drawdown=round(dd,2),reference=round(4750+bq*prices[end-1],2),executions=n)
report={"generated":datetime.datetime.now(datetime.timezone.utc).isoformat(),"source_updated":status["updated"],"mode":"historical evaluation, not live portfolio","assets":{}}
for asset,info in status["assets"].items():
    if info["status"]!="ok":
        report["assets"][asset]={"error":"Collection failed"}; continue
    try:
        rows=json.loads((p/(asset+".json")).read_text())["rows"]
        prices=[r["close"] for r in rows]; split=int(len(rows)*.7)
        if split<32 or len(rows)-split<2: raise ValueError("Insufficient history")
        kinds=["MA10/30","Trend20","RSI14"]
        dev=[simulate(prices,k,30,split) for k in kinds]
        chosen=max(dev,key=lambda r:r["equity"])["strategy"]
        report["assets"][asset]={"development":dev,"selected":chosen,"evaluation":simulate(prices,chosen,split,len(rows)),"from":rows[split]["date"],"to":rows[-1]["date"]}
    except Exception as e: report["assets"][asset]={"error":str(e)}
(p/"report.json").write_text(json.dumps(report,indent=2,allow_nan=False))
