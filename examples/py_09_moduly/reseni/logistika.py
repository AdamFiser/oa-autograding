import math
from random import choice
from statistics import median


def pocetKrabic(pocetKusu: int, kusuVKrabici: int) -> int:
    return math.ceil(pocetKusu / kusuVKrabici)


def vylosujVyherce(zakaznici: list[str]) -> str:
    return choice(zakaznici)


def medianTrzeb(trzby: list[float]) -> float:
    return median(trzby)
