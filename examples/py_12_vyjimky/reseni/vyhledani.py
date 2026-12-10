# Úkol C – Slovník a seznam – vzorové řešení


def preloz(slovnik: dict[str, str], slovo: str) -> str:
    try:
        return slovnik[slovo]
    except KeyError:
        return f"Slovo '{slovo}' neznám"


def polozka(seznam: list[str], index: int) -> str:
    try:
        return seznam[index]
    except IndexError:
        return f"Položka {index} neexistuje"


zvirata = {"dog": "pes", "cat": "kocka"}
nakup = ["rohlik", "chleba", "mleko"]

print(preloz(zvirata, "cat"))
print(preloz(zvirata, "rat"))
print(polozka(nakup, 5))
