# Úkol E – Hádání čísla
# Doplňte zpracování výjimek podle zadání v readme.md.
import random

rozsahOd = 10
rozsahDo = 20
nahodneCislo = random.randint(rozsahOd, rozsahDo)

while True:
    vstup = input("Zadejte číslo (-1 = konec): ")
    hledane = int(vstup)

    if hledane == -1:
        print("Prohra")
        break
    elif hledane > nahodneCislo:
        print("Hledané číslo je menší.")
    elif hledane < nahodneCislo:
        print("Hledané číslo je větší.")
    else:
        print("Bingo. Našel jsi číslo!")
        break

print(f"Konec hry. Hledané číslo bylo: {nahodneCislo}.")
