# Úkol E – Hádání čísla – vzorové řešení
import random

rozsahOd = 10
rozsahDo = 20
nahodneCislo = random.randint(rozsahOd, rozsahDo)

while True:
    vstup = input("Zadejte číslo (-1 = konec): ")
    try:
        hledane = int(vstup)
    except ValueError:
        print(f"'{vstup}' není celé číslo, zkuste to znovu.")
        continue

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
