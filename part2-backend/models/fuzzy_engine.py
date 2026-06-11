"""
WE SAVE — Fuzzy Logic Engine (Backend Module)
Personalized route safety scoring for any user profile.
"""

def trimf(x, a, b, c):
    if x <= a or x >= c: return 0.0
    elif a < x <= b: return (x - a) / (b - a)
    else: return (c - x) / (c - b)

def trapmf(x, a, b, c, d):
    if x <= a or x >= d: return 0.0
    elif a < x <= b: return (x - a) / (b - a)
    elif b < x <= c: return 1.0
    else: return (d - x) / (d - c)

MOBILITY_MAX_CONFIDENCE = {
    "bedridden": 1, "wheelchair_manual": 4,
    "wheelchair_electric": 5, "cane": 6, "walking": 10,
}

def effective_confidence(user: dict) -> int:
    raw = user.get("confidence_level", 5)
    cap = MOBILITY_MAX_CONFIDENCE.get(user.get("mobility_type", "walking"), 10)
    return min(raw, cap)

def score_segment(slope, water, width, obstruction, confidence):
    if obstruction == 1:
        return 0.0, "DANGEROUS", {"reason": "GISDRA obstruction active"}
    if water > 40:
        return 0.0, "DANGEROUS", {"reason": f"Flood depth critical: {water}cm"}

    sf = trapmf(slope,0,0,1.5,3.5); sm = trimf(slope,2,5,9); ss = trapmf(slope,7,10,15,15)
    wd = trapmf(water,0,0,3,6);     ws = trimf(water,4,12,22); wdp = trapmf(water,18,28,60,60)
    wn = trapmf(width,0,0,0.7,1.0); wa = trimf(width,0.8,1.4,2.2); ww = trapmf(width,1.8,2.5,3,3)
    cl = trapmf(confidence,0,0,2.5,4.5); cm = trimf(confidence,3,5,7.5); ch = trapmf(confidence,6,8,10,10)

    rules = [
        (min(cl,ss),10),(min(cl,ws),20),(min(cl,wn),15),(wdp,5),(min(cm,ss),25),
        (min(cm,ws),50),(min(ch,ws),55),(min(cl,sf,wd),45),(min(cm,wn),40),
        (min(ch,sf,wd),90),(min(cm,sf,wd,wa),80),(min(ch,sm,wd),70),(min(cm,sm,wd,ww),75),
    ]
    total_w = sum(a for a,_ in rules)
    score = (sum(a*s for a,s in rules)/total_w) if total_w > 0 else 50.0
    score = max(0.0, min(100.0, score))
    label = "DANGEROUS" if score < 35 else "CAUTION" if score < 60 else "SAFE"
    return round(score,2), label, {"slope_pct":slope,"water_depth_cm":water,"confidence_used":confidence}
