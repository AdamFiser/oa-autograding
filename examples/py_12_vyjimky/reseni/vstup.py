# Úkol A – Opakované zadání čísla – vzorové řešení


def nactiCeleCislo(vyzva: str) -> int:
    while True:
        try:
            return int(input(vyzva))
        except ValueError:
            print("Nebylo zadáno celé číslo!")


def nactiPocetKusu(vyzva: str) -> int:
    while True:
        try:
            pocet = int(input(vyzva))
        except ValueError:
            print("Nebylo zadáno celé číslo!")
        else:
            if pocet > 0:
                return pocet
            print("Počet kusů musí být kladný!")


cislo = nactiCeleCislo("Zadej celé číslo: ")
print("Zadáno:", cislo)
pocet = nactiPocetKusu("Počet kusů: ")
print("Objednáno kusů:", pocet)
