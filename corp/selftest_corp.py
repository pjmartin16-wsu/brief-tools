"""Self-test for corp_build.py (updated 1 Dec 2026 for the 23 Nov corporate-edition HOLD findings).
1. Rebuilding the corporate edition from the saved tape and supplement reproduces the expected bytes.
   The fixture is a build test, not a past edition: its tape is the 16 Nov 2026 Desk tape, and its FX block is the
   H.10 figures the 23 Nov 2026 bank editions printed (as of Nov 13), so the corporate and bank editions share one source.
2. The edition carries the scope and not-investment-advice lines, no "client's team" wording in the CTA, no ECB, no em dash,
   and BLS in Sources only when the supplement lists it.
3. The builder refuses a supplement that carries ECB rates or commercial paper.
Usage: python3 corp/selftest_corp.py   (from the repo root)"""
import hashlib, json, os, re, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
EXPECT = "7d5b61b779c79da2876285463eac02a15c6655c69bd6d896a31a5cabf22be797"
TAPE = os.path.join(HERE, "fixtures", "tape_2026-11-16.json"); SUPP = os.path.join(HERE, "fixtures", "supp_2026-11-16.json")
tmp = tempfile.mkdtemp(); out = os.path.join(tmp, "edition.html")
def build(supp, dest):
    return subprocess.run([sys.executable, os.path.join(HERE, "corp_build.py"), TAPE, supp, dest], capture_output=True, text=True)
fails = []
r = build(SUPP, out)
if r.returncode:
    print("CORP SELF-TEST FAIL: builder exited", r.returncode, r.stderr.strip()[-500:]); sys.exit(1)
raw = open(out, "rb").read(); got = hashlib.sha256(raw).hexdigest(); text = raw.decode("utf-8")
if got != EXPECT: fails.append(f"sha256 {got} (expected {EXPECT})")
if "—" in text: fails.append("em dash in edition")
for need in ("Generic market commentary, not tied to any institution; not investment advice.", "Every such decision stays with your institution.", "is not an investment adviser and is not registered as one", "Federal Reserve H.10"):
    if need not in text: fails.append(f"missing: {need}")
for bad in ("client&rsquo;s", "client.s team", "our clients", "ECB", "European Central Bank", "commercial paper"):
    if re.search(bad, text, re.I): fails.append(f"forbidden: {bad}")
S = json.load(open(SUPP, encoding="utf-8")); S.pop("sources_extra", None)
p = os.path.join(tmp, "nobls.json"); json.dump(S, open(p, "w")); o2 = os.path.join(tmp, "nobls.html")
if build(p, o2).returncode or "Bureau of Labor Statistics" in open(o2, encoding="utf-8").read():
    fails.append("BLS printed in Sources without sources_extra")
for key, val in (("ecb", {}), ("cp_nf_1m", {})):
    S2 = json.load(open(SUPP, encoding="utf-8")); S2[key] = val
    p = os.path.join(tmp, key + ".json"); json.dump(S2, open(p, "w"))
    if build(p, os.path.join(tmp, key + ".html")).returncode == 0: fails.append(f"builder accepted a supplement with {key}")
if fails:
    print("CORP SELF-TEST FAIL: " + "; ".join(fails)); sys.exit(1)
print("CORP SELF-TEST PASS")
