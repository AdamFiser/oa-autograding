# Úkol D – Sleva – vzorové řešení


def zlevni(cena: float, sleva: int) -> float:
    if sleva < 0 or sleva > 100:
        raise ValueError(f"Sleva musí být 0–100 %, zadáno: {sleva}")
    if cena < 0:
        raise ValueError(f"Cena nesmí být záporná, zadáno: {cena}")
    return cena * (100 - sleva) / 100


def popisSlevy(cena: float, sleva: int) -> str:
    try:
        novaCena = zlevni(cena, sleva)
    except ValueError:
        return "Neplatné zadání"
    return f"Cena po slevě: {novaCena:.2f} Kč"


print(popisSlevy(1000, 15))
print(popisSlevy(1000, 150))
