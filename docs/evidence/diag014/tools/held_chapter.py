"""Print the sentences of the held SRE chapter 6 copy around a few terms (read-only)."""
import html
import re
import sys

text = open("/Users/brock/GitHub/factory/corpus/inbox/sre2016monitoring.html", encoding="utf-8", errors="replace").read()
text = re.sub(r"<script.*?</script>|<style.*?</style>", " ", text, flags=re.S)
text = html.unescape(re.sub(r"<[^>]+>", " ", text))
text = re.sub(r"\s+", " ", text)
for term in sys.argv[1:]:
    print(f"=== {term}")
    for m in list(re.finditer(re.escape(term), text))[:3]:
        print("  ...", text[max(0, m.start() - 150): m.end() + 450], "...")
