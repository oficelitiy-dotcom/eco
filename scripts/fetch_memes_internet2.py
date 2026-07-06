# -*- coding: utf-8 -*-
"""Партия 2: мемы на новых шаблонах memegen (multi-panel поддержан)."""
import os, urllib.parse, urllib.request

OUT = "/Users/mac/Desktop/eco/memes_internet"
os.makedirs(OUT, exist_ok=True)
BASE = "https://api.memegen.link/images"

def enc(text):
    if not text: return "_"
    t = text.replace("_", "__").replace("-", "--").replace(" ", "_")
    t = t.replace("?", "~q").replace("&", "~a").replace("%", "~p")
    t = t.replace("#", "~h").replace("/", "~s")
    return urllib.parse.quote(t, safe="_~")

# (имя, шаблон, [строки...])
MEMES = [
    ("13_db_boyfriend", "db", ["иду выкинуть в общий бак", "увидел вывеску Экоград"]),
    ("14_doge", "doge", ["такое вторсырьё", "много переработка"]),
    ("15_disaster_girl", "disastergirl", ["выкинул 100 кг макулатуры", "вместо сдачи в Экоград"]),
    ("16_pigeon", "pigeon", ["", "это просто мусор?"]),
    ("17_aliens", "aliens", ["я не говорю что это магия", "но вторсырьё = деньги"]),
    ("18_rollsafe", "rollsafe", ["нельзя выкинуть вторсырьё", "если сдать его в Экоград"]),
    ("19_philosoraptor", "philosoraptor", ["если выкинуть вторсырьё в мусор", "оно правда станет мусором?"]),
    ("20_wonka", "wonka", ["ты сортируешь мусор?", "расскажи как спасаешь планету"]),
    ("21_oprah", "oprah", ["ты сдаёшь макулатуру!", "и ты! все сдают вторсырьё!"]),
    ("22_yodawg", "yodawg", ["слышал ты любишь переработку", "переработали вторсырьё чтобы сдал ещё"]),
    ("23_boardroom", "boardroom", ["как спасти планету?", "сдавать макулатуру", "сдавать плёнку", "выкинуть всё в один бак"]),
    ("24_stonks", "stonks", ["сдал вторсырьё в Экоград", "профит"]),
    ("25_panik_kalm", "panik-kalm-panik", ["дома гора макулатуры", "можно сдать в Экоград", "а ты не знаешь адрес"]),
    ("26_patrick", "patrick", ["куда девать весь мусор?", "сдать в Экоград"]),
]

ok, fail = 0, 0
for name, tmpl, lines in MEMES:
    path = "/".join(enc(x) for x in lines)
    url = f"{BASE}/{tmpl}/{path}.png?font=notosans"
    dst = f"{OUT}/{name}.png"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        data = urllib.request.urlopen(req, timeout=20).read()
        if data[:8] == b"\x89PNG\r\n\x1a\n":
            with open(dst, "wb") as f: f.write(data)
            print(f"OK   {name}  ({len(data)//1024} KB)"); ok += 1
        else:
            print(f"FAIL {name} — не PNG"); fail += 1
    except Exception as e:
        print(f"FAIL {name} — {e}"); fail += 1

print(f"\nГотово: {ok} ок, {fail} ошибок → {OUT}")
