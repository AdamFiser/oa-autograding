import eshop
from eshop import jeSkladem
from obchod.doprava import cenaDopravy
import logistika

print(f"Cena trička s DPH: {eshop.cenaVcetneDph(250)} Kč")
print(f"Průměrná cena: {round(eshop.prumernaCena([250, 690, 180]), 2)} Kč")
print(f"Mikina skladem: {jeSkladem(0)}")
print(f"Doprava za 3 kg: {cenaDopravy(3)} Kč")
print(f"Krabic pro 100 kusů: {logistika.pocetKrabic(100, 12)}")
