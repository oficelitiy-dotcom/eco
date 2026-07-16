#!/usr/bin/env python3
"""Правит ошибки оцифровки в исходном ВКЛ.xlsx. Перед записью кладёт рядом бэкап.
Правки подтверждены заказчиком 16.07.2026 при сверке с рукописным журналом (фото).

ВАЖНО — почему хирургия по XML, а не openpyxl: в файле 4 формулы (Q6, Q20, Q21, Q30).
openpyxl при сохранении выбрасывает кэшированные результаты формул, и книга, прочитанная
с data_only=True, отдаёт по ним None — свод разваливается (проверено 16.07.2026).
Правим только нужные байты, остальное остаётся как было.

Запускать повторно безопасно: если значение уже верное — пропускаем."""
import os, re, shutil, zipfile, datetime

SRC = os.path.expanduser("~/Downloads/Telegram Desktop/ВКЛ.xlsx")
BAK = SRC + f".bak-{datetime.date.today().isoformat()}"

OLD_NAME, NEW_NAME = "лот", "Сергиев Посад"
OLD_TOT, NEW_TOT = "1375226", "1375266"

z = zipfile.ZipFile(SRC)
parts = {n: z.read(n) for n in z.namelist()}
z.close()

ss = parts["xl/sharedStrings.xml"].decode("utf-8")
sh = parts["xl/worksheets/sheet1.xml"].decode("utf-8")

# --- проверки до записи: правим, только если картина ровно такая, как ожидаем ---
items = re.findall(r"<si>(.*?)</si>", ss, re.S)
idx = [i for i, s in enumerate(items) if s == f"<t>{OLD_NAME}</t>"]
cell = re.search(r'<c r="P42"[^>]*t="s"[^>]*><v>(\d+)</v></c>', sh)
h17 = re.search(r'(<c r="H17"[^>]*>)<v>%s</v>(</c>)' % OLD_TOT, sh)

todo = []
if len(idx) == 1 and cell and int(cell.group(1)) == idx[0]:
    refs = len(re.findall(r'<c [^>]*t="s"[^>]*><v>%d</v></c>' % idx[0], sh))
    if refs == 1:
        todo.append("name")
    else:
        print(f"  ! строка {OLD_NAME!r} используется в {refs} ячейках — НЕ трогаем")
elif f"<t>{NEW_NAME}</t>" in ss:
    print(f"  = имя уже {NEW_NAME!r} — пропускаем")
else:
    print(f"  ! P42 выглядит не так, как ожидали — НЕ трогаем")

if h17:
    todo.append("total")
elif f'<c r="H17"' in sh and NEW_TOT in sh:
    print(f"  = итог отгрузок уже {NEW_TOT} — пропускаем")
else:
    print("  ! H17 выглядит не так, как ожидали — НЕ трогаем")

if not todo:
    print("Править нечего.")
    raise SystemExit

if not os.path.exists(BAK):
    shutil.copy2(SRC, BAK)
    print(f"Бэкап: {BAK}")

if "name" in todo:
    ss = ss.replace(f"<si><t>{OLD_NAME}</t></si>", f"<si><t>{NEW_NAME}</t></si>", 1)
    parts["xl/sharedStrings.xml"] = ss.encode("utf-8")
    print(f"  ✔ P42: {OLD_NAME!r} → {NEW_NAME!r}")
    print("      29.06 / 355 000 ₽: в рукописи «С. Посад». К «Лот Коломна» (06.07) отношения не имеет.")
if "total" in todo:
    sh = sh[:h17.start()] + h17.group(1) + f"<v>{NEW_TOT}</v>" + h17.group(2) + sh[h17.end():]
    parts["xl/worksheets/sheet1.xml"] = sh.encode("utf-8")
    print(f"  ✔ H17: {OLD_TOT} → {NEW_TOT}")
    print("      Итог отгрузок: по строкам (вес × цена) выходит 1 375 266 ₽.")

with zipfile.ZipFile(SRC, "w", zipfile.ZIP_DEFLATED) as out:
    for n, data in parts.items():
        out.writestr(n, data)
print(f"Сохранено: {SRC}")
