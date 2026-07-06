# -*- coding: utf-8 -*-
"""Скачивает мемы с реальных шаблонов через memegen.link (Cyrillic)."""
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

# (имя файла, шаблон, верх, низ)
MEMES = [
    # DRAKE — нет/да
    ("01_drake_makulatura", "drake", "выкинуть макулатуру в общий бак", "сдать макулатуру в Экоград"),
    ("02_drake_polietilen", "drake", "плёнку и пакеты на свалку", "полиэтилен в Экоград — живёт заново"),
    ("03_drake_karton", "drake", "смять коробку в мусор", "сдать картон на переработку"),
    # THIS IS FINE
    ("04_fine_zaval", "fine", "квартира завалена коробками и плёнкой", "всё ок, отвезу в Экоград"),
    # SUCCESS KID
    ("05_success_dengi", "success", "накопил 100 кг макулатуры", "сдал и получил деньги"),
    # MOCKING SPONGEBOB
    ("06_spongebob", "spongebob", "нЕ бУдУ я СоРтИрОвАтЬ мУсОр", ""),
    # BUZZ — повсюду
    ("07_buzz_vtorsyrye", "buzz", "вторсырьё", "вторсырьё повсюду"),
    # TWO BUTTONS / DAILY STRUGGLE
    ("08_two_buttons", "ds", "выкинуть в общий мусор", "дойти до Экограда"),
    # GRU PLAN (4 панели)
    ("09_gru_plan", "gru", "собрать макулатуру и плёнку", "отвезти в Экоград",),
    # CHANGE MY MIND
    ("10_change_my_mind", "cmm", "сортировать вторсырьё — это база", ""),
    # EXPANDING / leftexit
    ("11_exit", "exit", "общий мусорный бак", "Экоград: картон, плёнка, макулатура"),
    # ONE DOES NOT SIMPLY (Boromir)
    ("12_boromir", "mordor", "нельзя просто так взять", "и выкинуть макулатуру в мусор"),
]

ok, fail = 0, 0
for name, tmpl, top, bottom in MEMES:
    url = f"{BASE}/{tmpl}/{enc(top)}/{enc(bottom)}.png?font=notosans"
    dst = f"{OUT}/{name}.png"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        data = urllib.request.urlopen(req, timeout=20).read()
        if data[:8] == b"\x89PNG\r\n\x1a\n":
            with open(dst, "wb") as f: f.write(data)
            print(f"OK   {name}  ({len(data)//1024} KB)"); ok += 1
        else:
            print(f"FAIL {name}  — не PNG"); fail += 1
    except Exception as e:
        print(f"FAIL {name}  — {e}"); fail += 1

print(f"\nГотово: {ok} ок, {fail} ошибок → {OUT}")
