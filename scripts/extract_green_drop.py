"""Extract 2025 Green Drop WSA scores from Annexure A of the DWS briefing to
Parliament's water committee (9 June 2026), pages 68-76 (one page per province).

Annexure A lists only WSAs that had at least one wastewater works in a critical
state (<31%) or disqualified, with the WSA's overall 2025 report ("2024 GD
Score") percentage. WSAs with no critical works are NOT in this table.

Usage: python extract_green_drop.py <pdf> <out.csv>
"""
import csv, re, sys
import pdfplumber

PROV = {68: 'EC', 69: 'FS', 70: 'GP', 71: 'KZN', 72: 'LP', 73: 'MP', 74: 'NC', 75: 'NW', 76: 'WC'}
ROW = re.compile(r'^(?P<name>.+?)\s+(?P<score>\d{1,3})%$')

def main(src, out):
    rows = []
    with pdfplumber.open(src) as pdf:
        for pno, prov in PROV.items():
            pg = pdf.pages[pno - 1]
            ws = pg.extract_words()
            h24 = [w for w in ws if w['text'] == '2024']
            h21 = [w for w in ws if w['text'] == '2021']
            score_hdr = sorted([w for w in ws if w['text'] == 'Score' and abs(w['top'] - h24[0]['top']) < 20 and abs(w['x0'] - h24[0]['x0']) < 120], key=lambda w: abs(w['x0'] - h24[0]['x0']))
            right = (score_hdr[0]['x1'] if score_hdr else h24[0]['x1'] + 30) + 12
            bottom = pg.height
            if h21 and h21[0]['x0'] < 400:          # 2021 table sits below the 2025 one
                bottom = h21[0]['top'] - 20
            text = pg.crop((0, h24[0]['bottom'], right, bottom)).extract_text() or ''
            for line in text.split('\n'):
                m = ROW.match(line.strip())
                if m and not m['name'].lower().startswith('total'):
                    rows.append({'province': prov, 'wsa_name': m['name'].strip(), 'gd2025_score_pct': int(m['score'])})
    with open(out, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['province', 'wsa_name', 'gd2025_score_pct'])
        w.writeheader(); w.writerows(rows)
    print(len(rows), 'rows ->', out)

if __name__ == '__main__':
    main(*sys.argv[1:3])
