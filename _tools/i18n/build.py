"""build.py — _tools/i18n/*.json → assets/js/i18n.js

사용법: python3 _tools/i18n/build.py
- en/zh/ja/vi.json 의 text 사전과 block 사전을 합쳐 i18n.template.js 에 주입한다.
- 한국어는 원문 그대로이므로 사전이 없다.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "..", "assets", "js", "i18n.js"))
LANGS = ["en", "zh", "ja", "vi"]


def load(lang):
    with open(os.path.join(HERE, lang + ".json"), encoding="utf-8") as f:
        return json.load(f)


def main():
    text = {}
    block = {}
    keys = {}
    for lang in LANGS:
        data = load(lang)
        text[lang] = data.get("text", {})
        keys[lang] = set(text[lang].keys())
        for key, html in data.get("block", {}).items():
            block.setdefault(key, {})[lang] = html

    template = open(os.path.join(HERE, "i18n.template.js"), encoding="utf-8").read()
    out = template.replace("__TEXT__", json.dumps(text, ensure_ascii=False, indent=1))
    out = out.replace("__BLOCK__", json.dumps(block, ensure_ascii=False, indent=1))
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(out)

    print("written", OUT, len(out), "bytes")
    print("text keys:", {k: len(v) for k, v in text.items()})
    print("block keys:", len(block))
    base = keys["en"]
    for lang in LANGS[1:]:
        missing = base - keys[lang]
        extra = keys[lang] - base
        print(lang, "missing vs en:", len(missing), "extra:", len(extra))
        for m in sorted(missing)[:20]:
            print("  missing:", m)
        for e in sorted(extra)[:10]:
            print("  extra:", e)


if __name__ == "__main__":
    main()
