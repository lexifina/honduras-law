"""Tratado General de Paz entre El Salvador y Honduras (Lima, 30 de octubre de 1980), Spanish authentic text,
as published in the United Nations Treaty Series, vol. 1310, No. I-21856, pp. 214-225.

    python -X utf8 tools/constitution/append.py lima <ocr-dir> --repo .

Source: https://treaties.un.org/doc/Publication/UNTS/Volume%201310/v1310.pdf (PDF pages 224-235, a scan).
<ocr-dir> holds two Tesseract 5 readings (language spa, --psm 6) of PDF pages 224-235 rendered at 400 dpi grey:
p223.txt ... p234.txt with the tessdata_best model and f223.txt ... f234.txt with the tessdata_fast model (file
numbers are 0-based page indexes). The run:
- takes the best reading, and where the fast reading has the same word with an accent the best one dropped, the
  accented form;
- applies the corrections in FIXES (each read off the scan);
- drops the Treaty Series running heads, page footers, editorial footnotes and footnote marks, and
  "[Signed - Signé]" marks; joins lines and pages into paragraphs, rejoining words hyphenated at line ends;
- writes international/tratado-general-de-paz-el-salvador-honduras-1980/: preambulo.md, art-001.md ... art-048.md,
  cierre.md (attestation clause and signatories), and the three instruments published with the Treaty:
  acta-1980-04-17.md, acta-xxx-1935-punto-5.md, acta-especial-1936-03-26.md.
README.md there is written by hand.
"""
import difflib
import os
import re
import unicodedata

FOLDER = "international/tratado-general-de-paz-el-salvador-honduras-1980"
PAGES = range(223, 235)

ACCENTS = {"linea": "línea", "Limites": "Límites", "limites": "límites", "dias": "días", "limitrofe": "limítrofe",
           "Limitrofes": "Limítrofes", "indole": "índole", "centimetros": "centímetros", "Capitulo": "Capítulo",
           "Articulo": "Artículo"}

FIXES = {
    224: [("el arti-\nculo", "el artí-\nculo")],
    226: [("* Sección Cuarta", "Sección Cuarta"), ("cuya-acta constitutiva?", "cuya acta constitutiva"),
          ("1% Demarcar", "1º) Demarcar"), ("2%) Delimitar", "2º) Delimitar")],
    227: [("3% Demarcar", "3º) Demarcar"), ("4%) Determinar", "4º) Determinar"), ("19) Hacer", "1º) Hacer"),
          ("2%) Demarcar", "2º) Demarcar"), ("39) Delimitar", "3º) Delimitar"), ("* celebrarse", "celebrarse")],
    228: [("Enel caso", "En el caso"), ("en una 0 más", "en una o más")],
    230: [("buena fe cl", "buena fe el"), ("cn dicho", "en dicho"), ("sobrc", "sobre"), ("csté", "esté"),
          ("unilatcralmente", "unilateralmente"), ("anterior, 0 como", "anterior, o como")],
    232: [("19 Que", "1º Que"), ("2% Reunida", "2º Reunida"), ("sc instalará", "se instalará")],
    233: [("N-? XXX", "N.º XXX"), ("«5.*", "«5.º"), ("punto 2.*", "punto 2.º"), ("inciso 3.*", "inciso 3.º"),
          ("VEINTITRES", "VEINTITRÉS"), ("REPU-", "REPÚ-"), ("eelebrada", "celebrada"), ("sc resolvió", "se resolvió"),
          ("del eerro", "del cerro")],
    234: [("en csta", "en esta"), ("Lórez", "LÓPEZ"), ("JosÉ", "JOSÉ"), ("trifimo,", "trifinio,")],
}

# Two-column signature blocks, set out one signatory per paragraph (read off the scan).
SIGNATURES = {
    231: ("[Signed", ["FIDEL CHÁVEZ MENA, Ministro de Relaciones Exteriores de El Salvador",
                      "CÉSAR A. ELVIR SIERRA, Secretario de Estado en el Despacho de Relaciones Exteriores de Honduras"]),
    232: ("[Signed", ["FIDEL CHÁVEZ MENA, Ministro de Relaciones Exteriores de El Salvador",
                      "CARLOS LÓPEZ CONTRERAS, Subsecretario de Relaciones Exteriores de Honduras"]),
}


START = re.compile(r"^(Artículo \d+\.|T\S*ULO [IVX]+\.|Cap\S*tulo [IVX]+\.|[a-z]\) |[IVX]+\) |\dº\)? |"
                   r"Sección \w+:|TRATADO GENERAL DE PAZ$|EN FE |Por (El Salvador|Guatemala|Honduras),)")


def strip(w):
    return "".join(c for c in unicodedata.normalize("NFD", w) if not unicodedata.combining(c))


def nacc(w):
    return sum(1 for c in unicodedata.normalize("NFD", w) if unicodedata.combining(c))


def merged(ocr, p):
    best = open(os.path.join(ocr, "p%d.txt" % p), encoding="utf-8").read()
    fast = re.findall(r"\S+", open(os.path.join(ocr, "f%d.txt" % p), encoding="utf-8").read())
    parts = re.split(r"(\s+)", best)
    words = parts[0::2]
    sm = difflib.SequenceMatcher(None, words, fast, autojunk=False)
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "replace" and i2 - i1 == j2 - j1:
            for k in range(i2 - i1):
                x, y = words[i1 + k], fast[j1 + k]
                if strip(x).lower() == strip(y).lower() and nacc(y) > nacc(x) and not y.isupper():
                    words[i1 + k] = y
    parts[0::2] = words
    return "".join(parts)


def heading(line):
    m = re.match(r"^(T\S*ULO|Cap\S*tulo)\s+([IVX]+)\.\s+(.*)$", line)
    if not m:
        return None
    kind = "TÍTULO" if m.group(1).upper().startswith("T") else "Capítulo"
    return "%s %s. %s" % (kind, m.group(2), m.group(3).upper())


def page_paragraphs(ocr, p):
    text = merged(ocr, p)
    for old, new in FIXES.get(p, []):
        if old not in text:
            raise SystemExit("p%d: fix not applicable: %r" % (p, old))
        text = text.replace(old, new)
    for old, new in ACCENTS.items():
        text = re.sub(r"\b%s\b" % old, new, text)
    lines = text.replace("\r", "").split("\n")
    out, cur = [], []
    sig = SIGNATURES.get(p)
    for i, line in enumerate(lines):
        s = line.strip()
        if i == 0 and "United Nations" in s:
            continue
        if s.startswith("[SPANISH TEXT") or s.startswith("Vol. 1310"):
            continue
        if re.match(r"^[!?¹²]\s*See ", s):
            break
        if sig and s.startswith(sig[0]):
            if cur:
                out.append(cur)
            out.extend([[x] for x in sig[1]])
            cur = []
            break
        if s.startswith("[Signed"):
            if cur:
                out.append(cur)
                cur = []
            continue
        if not s:
            if cur:
                out.append(cur)
                cur = []
            continue
        if cur and START.match(s):
            out.append(cur)
            cur = []
        cur.append(s)
    if cur:
        out.append(cur)
    return out


def join_lines(lines):
    text = ""
    for ln in lines:
        if text.endswith("-") and ln[:1].islower():
            text = text[:-1] + ln
        else:
            text = (text + " " + ln) if text else ln
    return text


def paragraphs(ocr):
    paras = []
    fixed = set()
    for p in PAGES:
        for para in page_paragraphs(ocr, p):
            sig = SIGNATURES.get(p)
            is_fixed = bool(sig) and len(para) == 1 and para[0] in sig[1]
            prev = paras[-1] if paras else None
            if (prev and not is_fixed and id(prev) not in fixed and not START.match(para[0])
                    and not re.search(r"[.:;»]$", prev[-1]) and not join_lines(prev).isupper()
                    and not join_lines(para).isupper() and not re.search(r"\d$", prev[-1])):
                prev.extend(para)
                continue
            paras.append(para)
            if is_fixed:
                fixed.add(id(para))
    return [join_lines(x) for x in paras]


def build(ocr, repo):
    paras = paragraphs(ocr)
    folder = os.path.join(repo, FOLDER)
    os.makedirs(folder, exist_ok=True)
    files = {}
    i = 0
    # title (two lines in the source, one paragraph here)
    assert paras[0].startswith("TRATADO GENERAL DE PAZ ENTRE"), paras[0]
    i = 2 if paras[1] == "SALVADOR Y DE HONDURAS" else 1
    pre = []
    while paras[i] != "TRATADO GENERAL DE PAZ":
        pre.append(paras[i])
        i += 1
    files["preambulo.md"] = ["# Preámbulo"] + pre
    i += 1
    cur = None
    structure = []
    while not paras[i].startswith("EN FE DE LO CUAL"):
        h = heading(paras[i])
        m = re.match(r"^Artículo (\d+)\.\s+(.*)$", paras[i])
        if h:
            structure.append(h)
        elif m:
            cur = "art-%03d.md" % int(m.group(1))
            files[cur] = ["# Artículo %s" % m.group(1), m.group(2)]
            structure.append("  Artículo %s" % m.group(1))
        else:
            files[cur].append(paras[i])
        i += 1
    cierre = []
    while paras[i] != "ACTA":
        cierre.append(paras[i])
        i += 1
    files["cierre.md"] = ["# Cierre"] + cierre
    i += 1
    acta = []
    while not paras[i].startswith("EXERTA DEL ACTA"):
        acta.append(paras[i])
        i += 1
    files["acta-1980-04-17.md"] = ["# Acta (Miami, 17 de abril de 1980)"] + acta
    title = paras[i]
    i += 1
    while paras[i].isupper():
        title = title[:-1] + paras[i] if title.endswith("-") else title + " " + paras[i]
        i += 1
    xxx = []
    while paras[i] != "ACTA ESPECIAL":
        xxx.append(paras[i])
        i += 1
    files["acta-xxx-1935-punto-5.md"] = ["# " + title] + xxx
    i += 1
    files["acta-especial-1936-03-26.md"] = ["# Acta especial"] + paras[i:]
    for name, body in files.items():
        with open(os.path.join(folder, name), "w", encoding="utf-8", newline="\n") as f:
            f.write("\n\n".join(body) + "\n")
    return files, structure


def main(argv):
    import argparse
    ap = argparse.ArgumentParser(prog="append.py lima")
    ap.add_argument("ocr")
    ap.add_argument("--repo", default=".")
    a = ap.parse_args(argv)
    files, structure = build(a.ocr, a.repo)
    print("%d files; %d articles" % (len(files), sum(1 for f in files if f.startswith("art-"))))
    print("\n".join(structure))
