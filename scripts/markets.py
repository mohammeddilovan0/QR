"""Borsa takvimi: Piyasa → Saatler ekranının okuduğu markets.json dosyasını üretir.

exchange_calendars kütüphanesinden (tatiller, yarım günler, saat değişiklikleri) önümüzdeki ~14 ayın
seanslarını alır. GitHub Actions'ta her gün çalışır (.github/workflows/markets.yml); kütüphane her
seferinde en son sürümüyle kurulduğu için borsaların değişiklikleri kendiliğinden gelir. Aralık ayın 1'inden
başlar; böylece dosya yalnız bir şey değiştiğinde (ya da ay dönünce) değişir, her gün gereksiz kayıt olmaz.
Seans: [açılış, kapanış, öğle arası başı, öğle arası sonu], 1970'ten beri dakika (UTC); ara yoksa son ikisi 0.
"""
import json, sys, datetime as dt
import pandas as pd
import exchange_calendars as xc

CODES = ['XNYS', 'XLON', 'XETR', 'XTKS', 'XHKG', 'XSHG', 'XASX']
m = lambda t: 0 if pd.isna(t) else int(t.timestamp() // 60)

def main(out):
    start = pd.Timestamp(dt.date.today().replace(day=1))
    end = start + pd.DateOffset(months=14)
    data = {'until': str(end.date()), 'ex': {}}
    for code in CODES:
        cal = xc.get_calendar(code)
        e = min(end, cal.last_session)
        sch = cal.schedule.loc[start:e]
        names = {}
        try:
            for d, n in cal.regular_holidays.holidays(start, e, return_name=True).items():
                names[str(d.date())] = str(n)
        except Exception:
            pass
        # Hafta içi olup seans olmayan günler tatildir (adı bilinmiyorsa "Tatil").
        sess = set(str(d.date()) for d in sch.index)
        hol = {}
        for d in pd.bdate_range(start, e):
            k = str(d.date())
            if k not in sess:
                hol[k] = names.get(k, 'Tatil')
        data['ex'][code] = {
            'until': str(e.date()),
            's': [[m(r.open), m(r.close), m(r.break_start), m(r.break_end)] for r in sch.itertuples()],
            'hol': hol,
        }
    # Takvim değişmediyse dosyaya dokunma (yalnız "updated" tarihi değişip her gün kayıt olmasın).
    try:
        old = json.load(open(out, encoding='utf-8'))
        if {k: v for k, v in old.items() if k != 'updated'} == data:
            print('değişiklik yok'); return
    except Exception:
        pass
    data['updated'] = dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d')
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, separators=(',', ':'))
    print('güncellendi')

if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'markets.json')
