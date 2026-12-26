"""Review-only repeated dialogue and restart candidates."""
import argparse
import json
import math
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path

def tokens(text):
    text=unicodedata.normalize("NFKC",text).casefold()
    return "".join(c if unicodedata.category(c)[0] in "LNM" else " " for c in text).split()

def spoken(text):
    words = tokens(text)
    # Only skip hesitation sounds before the start of a take.
    while words and words[0] in {"um", "umm", "uh", "uhh", "erm", "ummm"}:
        words.pop(0)
    return words


def detect(dialogue, threshold=.85, window=45):
    rows=sorted(dialogue,key=lambda x:x["start"])
    out=[]
    for i,a in enumerate(rows):
        x=spoken(a["text"])
        if len(x)<4 or not 0<=a["start"]<a["end"] or not math.isfinite(a["end"]):
            continue
        for j in range(i+1,len(rows)):
            b=rows[j]
            if b["start"]-a["end"]>window:
                break
            if not a["end"]<=b["start"]<b["end"] or not math.isfinite(b["end"]):
                continue
            y=spoken(b["text"])
            if len(y)<4:
                continue
            score=SequenceMatcher(None,x,y,autojunk=False).ratio()
            prefix=len(y)>len(x) and x==y[:len(x)]
            # Changed figures can be intentional (prices, dates or counts).
            figures = lambda words: [w for w in words if any(c.isdigit() for c in w)]
            if not prefix and figures(x)!=figures(y):
                continue
            if score>=threshold or prefix:
                out.append({"earlier":a,"later":b,"type":"possible_restart" if prefix else "possible_repeat","similarity":round(score,3),"review_required":True})
    return out

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("transcript",type=Path)
    p.add_argument("--report",type=Path,required=True)
    a=p.parse_args()
    data=json.loads(a.transcript.read_text(encoding="utf-8"))
    report={"candidates":detect(data["dialogue"]),"limitations":"Text similarity only; intentional repetition and ASR errors can trigger candidates. No automatic deletion or best-take selection. Restarts within one dialogue interval may be missed."}
    with a.report.open("x",encoding="utf-8") as f:
        json.dump(report,f,ensure_ascii=False,indent=2,allow_nan=False)

if __name__=="__main__":
    main()
