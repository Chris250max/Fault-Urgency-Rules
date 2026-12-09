"""Compare AI safety tags with hand-checked reference labels by message_id."""
import argparse, csv
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]

def read_csv(path):
    with Path(path).open(newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))

def compare(triage):
    checked=[r for r in triage if r.get("hand_checked","").strip().upper()=="TRUE"]
    if len({r["message_id"] for r in checked}) != len(checked):
        raise ValueError("Duplicate message_id in hand-checked records")
    result=[]
    for r in sorted(checked,key=lambda x:x["message_id"]):
        ai=r["urgency"]=="safety_urgent"
        human=r.get("hand_checked_safety_fault","").strip().upper()=="TRUE"
        result.append({"message_id":r["message_id"],"ai_safety_urgent":str(ai).upper(),
          "hand_checked_safety_fault":str(human).upper(),"match":str(ai==human).upper(),
          "missed_safety_fault":str(human and not ai).upper(),"message_text":r.get("message_text","")})
    return result

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--triage",type=Path,default=ROOT/"outputs"/"triage-results.csv")
    p.add_argument("--csv",type=Path,default=ROOT/"outputs"/"safety-tag-comparison-60.csv")
    p.add_argument("--report",type=Path,default=ROOT/"outputs"/"safety-tag-validation-report.md")
    a=p.parse_args(); rows=compare(read_csv(a.triage))
    a.csv.parent.mkdir(parents=True,exist_ok=True)
    with a.csv.open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    tp=sum(r["ai_safety_urgent"]=="TRUE" and r["hand_checked_safety_fault"]=="TRUE" for r in rows)
    fn=sum(r["missed_safety_fault"]=="TRUE" for r in rows)
    tn=sum(r["ai_safety_urgent"]=="FALSE" and r["hand_checked_safety_fault"]=="FALSE" for r in rows)
    fp=sum(r["ai_safety_urgent"]=="TRUE" and r["hand_checked_safety_fault"]=="FALSE" for r in rows)
    text=f"""# Safety-tag validation report

Compared AI safety tags with {len(rows)} hand-checked records, matched by `message_id`.

| Measure | Result |
|---|---:|
| True positives | {tp} |
| False negatives (missed checked safety faults) | {fn} |
| True negatives | {tn} |
| False positives | {fp} |
| Recall/sensitivity on checked safety faults | {tp/(tp+fn):.1%} |
| Accuracy on this checked sample | {(tp+tn)/len(rows):.1%} |

**Limit:** all {len(rows)} hand-checked records are safety-positive. This sample measures recall for those positive cases, but cannot estimate specificity, precision, or false-positive rate. The 240 unreviewed rows are not verified negatives.

## Missed hand-checked safety faults

{chr(10).join('- '+r['message_id']+': '+r['message_text'] for r in rows if r['missed_safety_fault']=='TRUE') or '- None in this checked sample.'}

Row-level details are written to `safety-tag-comparison-60.csv`.
"""
    a.report.write_text(text,encoding="utf-8")
    print(f"Compared {len(rows)} hand-checked records; misses: {fn}")
if __name__=="__main__": main()
