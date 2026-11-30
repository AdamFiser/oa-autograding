"""Výpočty cen pro e-shop."""
import statistics as stat

SAZBA_DPH: float = 0.21


def cenaVcetneDph(cena: float, sazbaDph: float = SAZBA_DPH) -> float:
    """Vrátí cenu včetně DPH zaokrouhlenou na haléře."""
    return round(cena * (1 + sazbaDph), 2)


def jeSkladem(pocetKusu: int) -> bool:
    return pocetKusu > 0


def prumernaCena(ceny: list[float]) -> float:
    return stat.mean(ceny)


def main() -> None:
    print(cenaVcetneDph(250))
    print(prumernaCena([250, 690, 180]))


if __name__ == "__main__":
    main()
