def calcola_punteggio(euribor, tasso_mutuo, prezzo_mq, ltv=None):
    punteggio = 50
    motivazioni = []

    # Valutazione Euribor
    if euribor < 2:
        punteggio += 15
        motivazioni.append("Euribor basso: condizione favorevole.")
    elif euribor <= 3:
        motivazioni.append("Euribor intermedio: condizione neutra.")
    else:
        punteggio -= 15
        motivazioni.append("Euribor alto: condizione sfavorevole.")

    # Valutazione tasso mutuo
    if tasso_mutuo < 3:
        punteggio += 20
        motivazioni.append("Tasso mutuo conveniente.")
    elif tasso_mutuo <= 4:
        motivazioni.append("Tasso mutuo intermedio.")
    else:
        punteggio -= 20
        motivazioni.append("Tasso mutuo elevato.")

    # Valutazione prezzo al metro quadro
    if prezzo_mq < 4000:
        punteggio += 15
        motivazioni.append("Prezzo al metro quadro interessante.")
    elif prezzo_mq <= 6000:
        motivazioni.append("Prezzo al metro quadro nella media.")
    else:
        punteggio -= 15
        motivazioni.append("Prezzo al metro quadro elevato.")

    # Valutazione LTV
    if ltv is not None:
        if ltv <= 70:
            punteggio += 15
            motivazioni.append("LTV prudente: maggiore anticipo e rischio più contenuto.")
        elif ltv <= 80:
            punteggio += 5
            motivazioni.append("LTV nella fascia standard: situazione generalmente sostenibile.")
        elif ltv <= 90:
            punteggio -= 10
            motivazioni.append("LTV alto: possibile maggiore selettività da parte delle banche.")
        else:
            punteggio -= 25
            motivazioni.append("LTV molto alto: mutuo più difficile da ottenere e potenzialmente meno conveniente.")

    # Limiti del punteggio
    if punteggio > 100:
        punteggio = 100

    if punteggio < 0:
        punteggio = 0

    return punteggio, motivazioni