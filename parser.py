import re
from datetime import date, timedelta

DEV = str.maketrans("०१२३४५६७८९", "0123456789")
WORDS = {"one":1,"two":2,"three":3,"four":4,"five":5,"six":6,"seven":7,"eight":8,"nine":9,"ten":10,
 "एक":1,"दो":2,"तीन":3,"चार":4,"पांच":5,"पाँच":5,"छह":6,"छः":6,"सात":7,"आठ":8,"नौ":9,"दस":10,
 "दोन":2,"पाच":5,"सहा":6,"नऊ":9,"दहा":10}
MEDS = {
 "Iron/IFA": r"iron|ifa|आयरन|आयर्न|लोह|लोहा",
 "Calcium": r"calcium|कैल्शियम|कॅल्शियम",
 "Folic acid": r"folic|फोलिक",
 "ORS": r"\bors\b|ओआरएस",
 "Zinc": r"zinc|ज़िंक|जिंक",
 "Vitamin A": r"vitamin a|विटामिन ए",
 "Paracetamol": r"paracetamol|पैरासिटामोल",
}
VACC = {
 "BCG": r"bcg|बीसीजी", "OPV": r"opv|ओपीवी|polio|पोलियो", "Pentavalent": r"penta|पेंटा",
 "Measles/MR": r"measles|\bmr\b|खसरा|गोवर", "DPT": r"dpt|डीपीटी", "Hepatitis B": r"hepatitis|हेपेटाइटिस",
 "TT": r"\btt\b|टीटी|टिटनेस",
}
DANGER = r"bleeding|ब्लीडिंग|रक्तस्राव|रक्तस्त्राव|swelling|सूजन|सूज|fits|seizure|दौरे|झटके|fever|बुखार|ताप|reduced movement|बच्चा नहीं हिल"
STOP = r"(?:\d|pregnan|गर्भवती|प्रेग्नेंट|गरोदर|bp\b|बीपी|age\b|उम्र|वय|vaccin|टीका|लस)"

def last(pattern, s):
    ms = list(re.finditer(pattern, s))
    return ms[-1] if ms else None

def parse(text, base=None, correction=False, overrides=None):
    t = (text or "").translate(DEV).strip()
    low = t.lower()
    for w, n in WORDS.items():
        low = re.sub(r"(?<![\w])%s(?=\s*(?:months?|महीने|महिने|माह|महिन्या|days?|din|दिन|दिवस|weeks?|हफ्ते|आठवडे))" % w, str(n), low)
    f = {"meds": [], "vaccines": [], "flags": []}

    m = last(r"(?:patient\s*)?(?:name\s*(?:is)?|naam|नाम|नाव)\s*[:\-]?\s*([^,।\d\n]+?)(?=\s%s|[,।\n]|$)" % STOP, low)
    if m: f["name"] = m.group(1).strip().title()
    else:
        m = re.match(r"\s*([^\d,।\n]+?)(?=\s%s|[,।\n]|$)" % STOP, low)
        if m and 0 < len(m.group(1).split()) <= 4: f["name"] = m.group(1).strip().title()

    m = last(r"(\d{1,2})\s*(?:month|months|महीने|महिने|माह|महिन्या|महिन्यांची)", low)
    if m: f["pregnancy_months"] = int(m.group(1))
    if re.search(r"pregnan|गर्भवती|प्रेग्नेंट|गरोदर", low) or f.get("pregnancy_months"):
        f["type"] = "Pregnancy check-up"
    elif any(re.search(p, low) for p in VACC.values()) or re.search(r"vaccin|टीका|लस", low):
        f["type"] = "Child vaccination"
    else:
        f["type"] = "General follow-up"

    m = last(r"(\d{2,3})\s*(?:/|by|बाय|over|ऑन)\s*(\d{2,3})", low)
    if m: f["bp_sys"], f["bp_dia"] = int(m.group(1)), int(m.group(2))

    for k, p in MEDS.items():
        if re.search(p, low): f["meds"].append(k)
    for k, p in VACC.items():
        if re.search(p, low): f["vaccines"].append(k)

    cands = []
    for mm in re.finditer(r"(\d+)\s*(days?|din|दिन|दिवस)", low): cands.append((mm.start(), int(mm.group(1))))
    for mm in re.finditer(r"(\d+)\s*(weeks?|हफ्ते|हफ्ता|सप्ताह|आठवडे|आठवड्या)", low): cands.append((mm.start(), int(mm.group(1)) * 7))
    for mm in re.finditer(r"a week|one week|एक हफ्ते|एक सप्ताह|एक आठवड", low): cands.append((mm.start(), 7))
    for mm in re.finditer(r"tomorrow|कल|उद्या", low): cands.append((mm.start(), 1))
    if cands:
        f["next_visit"] = (date.today() + timedelta(days=sorted(cands)[-1][1])).isoformat()

    f["danger"] = bool(re.search(DANGER, low))
    for k, v in (overrides or {}).items(): f[k] = v

    flags = []
    s, d = f.get("bp_sys"), f.get("bp_dia")
    if s and d:
        if s >= 160 or d >= 110: flags.append("SEVERE high BP (%d/%d)" % (s, d))
        elif s >= 140 or d >= 90: flags.append("High BP (%d/%d)" % (s, d))
    if f["danger"]: flags.append("Danger sign mentioned")
    f["flags"] = flags
    f["refer"] = bool(flags)
    return f
