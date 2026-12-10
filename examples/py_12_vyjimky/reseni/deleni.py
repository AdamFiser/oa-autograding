# Úkol B – Dělení – vzorové řešení


def vydel(a: str, b: str) -> str:
    try:
        delenec = int(a)
        delitel = int(b)
        return f"Výsledek {delenec / delitel}, celé dělení {delenec // delitel}, zbytek {delenec % delitel}"
    except ValueError:
        return "Zadej celá čísla"
    except ZeroDivisionError:
        return "Nulou dělit nelze"


a = input("Dělenec: ")
b = input("Dělitel: ")
print(vydel(a, b))
