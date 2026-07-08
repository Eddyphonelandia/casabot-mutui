from database import *

crea_database()

salva_dati(
    "2026-07-08",
    2.1,
    3.0,
    4500,
    "Prima rilevazione"
)

print(leggi_dati())