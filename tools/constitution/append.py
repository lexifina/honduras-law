"""Status and amendment notes for the Constitución de la República de Honduras (constitucion/notes.json).

    pdftotext <oas.pdf> oas.txt
    python -X utf8 tools/constitution/append.py oas.txt --repo .

oas.pdf is the consolidated text the constitucion/ folder was built from (Organización de los Estados Americanos,
"Constitución de la República, actualizada noviembre 2021"):
https://www.oas.org/ext/Portals/33/adam/Content/RsU8CsGIXU29uci6sllzCw/Text/ConstituciondelaRepublica(actualizadanoviembre2021).pdf

What it does:
- reads the numbered footnotes of that text (one per amended, added, interpreted or repealed provision: decree,
  La Gaceta number and date, ratifying decree) and writes them, verbatim, as the "notes" list of
  constitucion/notes.json, in footnote order;
- adds the fixed "status" entries below (provisions repealed, and constitutional reforms published but not yet
  ratified), each with its official source;
- adds one line about notes.json to constitucion/README.md (after the heading block) if it is not there yet;
- checks that every note it wrote occurs in the source text after whitespace normalisation and prints "N/N match".

With "lima" as first argument it builds the Tratado General de Paz of 1980 named in the Constitution instead;
see lima_1980.py.

It does not commit; the commit is made by hand with author date noon (UTC-6) on the In-force day in its trailer.
"""
import argparse
import json
import os
import re
import sys

OAS = ("https://www.oas.org/ext/Portals/33/adam/Content/RsU8CsGIXU29uci6sllzCw/Text/"
       "ConstituciondelaRepublica(actualizadanoviembre2021).pdf")
GACETA_35902 = "https://d7.amerika21.de/files/a21/docs/2022/21_de_abril_2022_gaceta_no._35902.pdf"
TSC_53_2026 = "https://www.tsc.gob.hn/web/leyes/Decreto-53-2026.pdf"

STATUS = [
    {"provision": "Artículo 370", "state": "repealed",
     "by": "Decreto No. 268-2002 (La Gaceta No. 29,691, 2002-01-25), ratificado por Decreto No. 2-2002 "
           "(La Gaceta No. 29,800, 2002-06-06)",
     "date": "2002-06-06", "source": OAS},
    {"provision": "Artículo 377", "state": "repealed",
     "by": "Decreto No. 262-2000 (La Gaceta No. 29,414, 2001-02-26), ratificado por Decreto No. 38-2001 "
           "(La Gaceta No. 29,489, 2001-05-29)",
     "date": "2001-05-29", "source": OAS},
    {"provision": "Artículos 294, 303, 304 y 329 (reformas de los Decretos No. 236-2012 y No. 9-2013, "
                  "Zonas de Empleo y Desarrollo Económico)",
     "state": "repealed",
     "by": "Decreto No. 32-2022 (La Gaceta No. 35,902, 2022-04-21), artículo 1: deroga en su totalidad los "
           "Decretos No. 236-2012 y No. 9-2013; artículo 3: debe ser ratificado en la subsiguiente legislatura "
           "ordinaria y entra en vigencia el día de su publicación. El texto de constitucion/ aún muestra la "
           "redacción reformada de 2013.",
     "date": "2022-04-21", "source": GACETA_35902},
    {"provision": "Artículos 189, 190, 194, 195, 201, 207, 208, 218, 241, 245 numeral 6) y 312 "
                  "(reformas del Decreto No. 53-2026)",
     "state": "not-in-force",
     "by": "Decreto No. 53-2026 (La Gaceta No. 37,125, 2026-04-24), artículo 4: debe ratificarse "
           "constitucionalmente en la siguiente legislatura ordinaria en cuanto a las reformas constitucionales. "
           "El texto de constitucion/ no incluye estas reformas.",
     "date": "2026-04-24", "source": TSC_53_2026},
]

README_LINE = ("Notas de reforma, interpretación y derogación por artículo, y el estado de reformas derogadas o "
               "pendientes de ratificación: [notes.json](notes.json).")

FOOT = re.compile(r"^(\d{1,3}) ?((?:Art[íi]culo|Cap[íi]tulo|T[íi]tulo|Secci[óo]n|Pre[áa]mbulo)\b.*)$")
PROV = re.compile(r"^((?:Art[íi]culo|Cap[íi]tulo|T[íi]tulo|Secci[óo]n)\.? ?[0-9IVXL]+(?:-[A-Z])?)")


def norm(s):
    return re.sub(r"\s+", " ", s).strip()


def read_text(path):
    raw = open(path, "rb").read()
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("latin-1")


def footnotes(text):
    seen = {}
    for line in text.replace("\r", "").split("\n"):
        m = FOOT.match(line.strip())
        if m and int(m.group(1)) not in seen:
            seen[int(m.group(1))] = norm(m.group(2))
    return seen


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "lima":
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import lima_1980
        return lima_1980.main(sys.argv[2:])
    ap = argparse.ArgumentParser()
    ap.add_argument("source_txt")
    ap.add_argument("--repo", default=".")
    a = ap.parse_args()
    text = read_text(a.source_txt)
    notes = footnotes(text)
    nums = sorted(notes)
    missing = [n for n in range(1, nums[-1] + 1) if n not in notes]
    if missing:
        sys.exit("footnotes missing: %s" % missing)
    out = []
    for n in nums:
        m = PROV.match(notes[n])
        prov = re.sub(r"\.? ", " ", m.group(1)).replace("Articulo", "Artículo") if m else notes[n].split(".")[0]
        out.append({"provision": prov, "note": notes[n], "source": OAS})
    body = {"status": STATUS, "notes": out}
    folder = os.path.join(a.repo, "constitucion")
    with open(os.path.join(folder, "notes.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(body, f, ensure_ascii=False, indent=2)
        f.write("\n")
    readme = os.path.join(folder, "README.md")
    lines = open(readme, encoding="utf-8").read().split("\n")
    if README_LINE not in lines:
        lines[4:4] = [README_LINE, ""]
        with open(readme, "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(lines))
    flat = norm(text)
    ok = sum(1 for o in out if o["note"] in flat)
    print("%d/%d match" % (ok, len(out)))


if __name__ == "__main__":
    main()
