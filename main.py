from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

from database import (
    crea_database,
    leggi_ultimo_dato,
    salva_dati,
    leggi_dati,
    salva_profilo_personale,
    leggi_profilo_personale,
    aggiorna_tasso_profilo,
    salva_zona_interesse,
    leggi_zona_interesse,
    salva_indicatori_mercato,
    leggi_ultimo_mercato,
    aggiorna_prezzo_zona,
    leggi_storico_mercato,
    leggi_ultimi_due_mercato,
    salva_soglia_alert,
    leggi_soglia_alert,
    salva_chat_id,
    leggi_chat_id   
)

from analisi import calcola_punteggio
from fonti.euribor import recupera_euribor
from fonti.bce import recupera_tasso_bce
from fonti.mutui import recupera_tasso_mutuo_medio
from apscheduler.schedulers.asyncio import AsyncIOScheduler
import os
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TELEGRAM_TOKEN")

if TOKEN is None:
    raise Exception("TELEGRAM_TOKEN non trovato. Controlla il file .env.")


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):

    chat_id = update.effective_chat.id
    salva_chat_id(chat_id)

    await update.message.reply_text(
        "Ciao! Sono CasaBot, il tuo assistente per valutare casa, mutuo, rata e LTV.\n\n"
        "Ho salvato questa chat per poterti inviare eventuali alert automatici.\n\n"
        "Scrivi /help per vedere tutti i comandi disponibili."
    )


async def analisi(update: Update, context: ContextTypes.DEFAULT_TYPE):

    ultimo_dato = leggi_ultimo_dato()
    ultimo_mercato = leggi_ultimo_mercato()

    if ultimo_dato is None and ultimo_mercato is None:
        await update.message.reply_text(
            "Non ho ancora dati sufficienti.\n\n"
            "Puoi salvare gli indicatori di mercato con:\n"
            "/salvamercato 2.1 2.75 3.5\n\n"
            "e la zona con:\n"
            "/salvazona Milano 5200"
        )
        return

    data = None
    note = ""

    if ultimo_dato is not None:
        data, euribor_db, tasso_mutuo_db, prezzo_mq_db, valore_casa, importo_mutuo, note = ultimo_dato
    else:
        euribor_db = None
        tasso_mutuo_db = None
        prezzo_mq_db = None
        valore_casa = None
        importo_mutuo = None

    if ultimo_mercato is not None:
        data_mercato, euribor, tasso_mutuo, tasso_bce = ultimo_mercato
        data = data_mercato
        fonte_mercato = "indicatori di mercato salvati"
    else:
        euribor = euribor_db
        tasso_mutuo = tasso_mutuo_db
        tasso_bce = None
        fonte_mercato = "ultima rilevazione salvata"

    zona = leggi_zona_interesse()

    if zona is not None:
        zona_interesse, prezzo_mq = zona
        fonte_prezzo = f"zona salvata: {zona_interesse}"
    else:
        zona_interesse = None
        prezzo_mq = prezzo_mq_db
        fonte_prezzo = "ultima rilevazione salvata"

    profilo_salvato = leggi_profilo_personale()

    if profilo_salvato is not None:
        valore_casa_profilo, importo_mutuo_profilo, tasso_annuo_profilo, anni, reddito_mensile = profilo_salvato

        if valore_casa is None:
            valore_casa = valore_casa_profilo

        if importo_mutuo is None:
            importo_mutuo = importo_mutuo_profilo

    ltv = None

    if valore_casa and importo_mutuo:
        ltv = (importo_mutuo / valore_casa) * 100

    if euribor is None or tasso_mutuo is None or prezzo_mq is None:
        await update.message.reply_text(
            "Mi mancano alcuni dati per calcolare l'analisi.\n\n"
            "Controlla di aver salvato almeno:\n"
            "/salvamercato 2.1 2.75 3.5\n"
            "/salvazona Milano 5200"
        )
        return

    punteggio, motivazioni = calcola_punteggio(
        euribor=euribor,
        tasso_mutuo=tasso_mutuo,
        prezzo_mq=prezzo_mq,
        ltv=ltv
    )

    messaggio = f"""Analisi acquisto casa

Data rilevazione: {data}

Euribor: {euribor:.2f}%
Tasso mutuo medio: {tasso_mutuo:.2f}%"""

    if tasso_bce is not None:
        messaggio += f"\nTasso BCE: {tasso_bce:.2f}%"

    messaggio += f"""

Fonte mercato: {fonte_mercato}

Prezzo medio case: {prezzo_mq:,.0f} €/mq
Fonte prezzo: {fonte_prezzo}

"""

    if valore_casa and importo_mutuo and ltv is not None:
        messaggio += f"""Valore casa: {valore_casa:,.0f} €
Importo mutuo: {importo_mutuo:,.0f} €
LTV: {ltv:.1f}%

"""

    messaggio += f"""Punteggio: {punteggio}/100

"""

    messaggio += "\n".join(motivazioni)

    if note:
        messaggio += f"\n\nNote: {note}"

    await update.message.reply_text(messaggio)

async def aggiungi(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if len(context.args) < 6:
        await update.message.reply_text(
            "Formato non corretto.\n\nUsa:\n/aggiungi DATA EURIBOR TASSO_MUTUO PREZZO_MQ VALORE_CASA IMPORTO_MUTUO NOTE\n\nEsempio:\n/aggiungi 2026-07-10 1.8 2.7 3900 250000 200000 Rilevazione con LTV"
        )
        return

    try:
        data = context.args[0]
        euribor = float(context.args[1])
        tasso_mutuo = float(context.args[2])
        prezzo_mq = float(context.args[3])
        valore_casa = float(context.args[4])
        importo_mutuo = float(context.args[5])

        if len(context.args) > 6:
            note = " ".join(context.args[6:])
        else:
            note = ""

        salva_dati(
            data=data,
            euribor=euribor,
            tasso_mutuo=tasso_mutuo,
            prezzo_mq=prezzo_mq,
            valore_casa=valore_casa,
            importo_mutuo=importo_mutuo,
            note=note
        )

        await update.message.reply_text(
            f"Dato salvato correttamente.\n\n"
            f"Data: {data}\n"
            f"Euribor: {euribor}%\n"
            f"Tasso mutuo: {tasso_mutuo}%\n"
            f"Prezzo medio: {prezzo_mq} €/mq\n"
            f"Valore casa: {valore_casa:,.0f} €\n"
            f"Importo mutuo: {importo_mutuo:,.0f} €\n"
            f"Note: {note}"
        )

    except ValueError:
        await update.message.reply_text(
            "Errore nei valori inseriti. Euribor, tasso mutuo, prezzo medio, valore casa e importo mutuo devono essere numeri.\n\n"
            "Esempio:\n/aggiungi 2026-07-10 1.8 2.7 3900 250000 200000 Rilevazione con LTV"
        )

async def storico(update: Update, context: ContextTypes.DEFAULT_TYPE):

    dati = leggi_dati()

    if not dati:
        await update.message.reply_text("Non ci sono ancora rilevazioni salvate.")
        return

    messaggio = "Storico ultime rilevazioni:\n\n"

    for dato in dati[:5]:
        id_riga, data, euribor, tasso_mutuo, prezzo_mq, note = dato

        messaggio += (
            f"Data: {data}\n"
            f"Euribor: {euribor}%\n"
            f"Tasso mutuo: {tasso_mutuo}%\n"
            f"Prezzo medio: {prezzo_mq} €/mq\n"
        )

        if note:
            messaggio += f"Note: {note}\n"

        messaggio += "\n"

    await update.message.reply_text(messaggio)

async def ltv(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if len(context.args) < 2:
        await update.message.reply_text(
            "Formato non corretto.\n\nUsa:\n/ltv VALORE_CASA IMPORTO_MUTUO\n\nEsempio:\n/ltv 250000 200000"
        )
        return

    try:
        valore_casa = float(context.args[0])
        importo_mutuo = float(context.args[1])

        if valore_casa <= 0 or importo_mutuo <= 0:
            await update.message.reply_text(
                "Valore casa e importo mutuo devono essere maggiori di zero."
            )
            return

        if importo_mutuo > valore_casa:
            await update.message.reply_text(
                "Attenzione: l'importo del mutuo non può essere superiore al valore della casa."
            )
            return

        ltv = (importo_mutuo / valore_casa) * 100
        anticipo = valore_casa - importo_mutuo

        if ltv <= 70:
            valutazione = "LTV prudente: situazione generalmente più favorevole per ottenere condizioni migliori."
        elif ltv <= 80:
            valutazione = "LTV nella fascia più comune: molte banche finanziano fino all'80% del valore dell'immobile."
        elif ltv <= 90:
            valutazione = "LTV alto: possibile, ma spesso con condizioni più selettive o tassi meno favorevoli."
        else:
            valutazione = "LTV molto alto: mutui oltre il 90% sono più difficili da ottenere e richiedono valutazioni più stringenti."

        messaggio = f"""Calcolo LTV

Valore casa: {valore_casa:,.0f} €
Importo mutuo: {importo_mutuo:,.0f} €
Anticipo necessario: {anticipo:,.0f} €

LTV: {ltv:.1f}%

{valutazione}
"""

        await update.message.reply_text(messaggio)

    except ValueError:
        await update.message.reply_text(
            "Errore nei valori inseriti. Usa solo numeri.\n\nEsempio:\n/ltv 250000 200000"
        )

async def rata(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if len(context.args) < 3:
        await update.message.reply_text(
            "Formato non corretto.\n\n"
            "Usa:\n"
            "/rata IMPORTO_MUTUO TASSO_ANNUO ANNI\n\n"
            "Esempio:\n"
            "/rata 200000 2.7 25"
        )
        return

    try:
        importo_mutuo = float(context.args[0])
        tasso_annuo = float(context.args[1])
        anni = int(context.args[2])

        if importo_mutuo <= 0 or tasso_annuo < 0 or anni <= 0:
            await update.message.reply_text(
                "Importo mutuo e anni devono essere maggiori di zero. Il tasso non può essere negativo."
            )
            return

        numero_rate = anni * 12
        tasso_mensile = (tasso_annuo / 100) / 12

        if tasso_mensile == 0:
            rata_mensile = importo_mutuo / numero_rate
        else:
            rata_mensile = importo_mutuo * (
                tasso_mensile * (1 + tasso_mensile) ** numero_rate
            ) / (
                ((1 + tasso_mensile) ** numero_rate) - 1
            )

        totale_pagato = rata_mensile * numero_rate
        interessi_totali = totale_pagato - importo_mutuo

        messaggio = f"""Stima rata mutuo

Importo mutuo: {importo_mutuo:,.0f} €
Tasso annuo: {tasso_annuo:.2f}%
Durata: {anni} anni

Rata mensile stimata: {rata_mensile:,.2f} €

Totale pagato: {totale_pagato:,.2f} €
Interessi totali stimati: {interessi_totali:,.2f} €

Nota: questa è una simulazione indicativa e non include spese accessorie, assicurazioni, istruttoria, perizia o imposte.
"""

        await update.message.reply_text(messaggio)

    except ValueError:
        await update.message.reply_text(
            "Errore nei valori inseriti.\n\n"
            "Esempio corretto:\n"
            "/rata 200000 2.7 25"
        )
def calcola_rata(importo_mutuo, tasso_annuo, anni):
    numero_rate = anni * 12
    tasso_mensile = (tasso_annuo / 100) / 12

    if tasso_mensile == 0:
        rata_mensile = importo_mutuo / numero_rate
    else:
        rata_mensile = importo_mutuo * (
            tasso_mensile * (1 + tasso_mensile) ** numero_rate
        ) / (
            ((1 + tasso_mensile) ** numero_rate) - 1
        )

    totale_pagato = rata_mensile * numero_rate
    interessi_totali = totale_pagato - importo_mutuo

    return rata_mensile, totale_pagato, interessi_totali


async def scenario(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if len(context.args) < 2:
        await update.message.reply_text(
            "Formato non corretto.\n\n"
            "Usa:\n"
            "/scenario IMPORTO_MUTUO TASSO_ANNUO\n\n"
            "Esempio:\n"
            "/scenario 200000 2.7"
        )
        return

    try:
        importo_mutuo = float(context.args[0])
        tasso_annuo = float(context.args[1])

        if importo_mutuo <= 0 or tasso_annuo < 0:
            await update.message.reply_text(
                "Importo mutuo deve essere maggiore di zero. Il tasso non può essere negativo."
            )
            return

        durate = [20, 25, 30]

        messaggio = f"""Confronto scenari mutuo

Importo mutuo: {importo_mutuo:,.0f} €
Tasso annuo: {tasso_annuo:.2f}%

"""

        for anni in durate:
            rata_mensile, totale_pagato, interessi_totali = calcola_rata(
                importo_mutuo=importo_mutuo,
                tasso_annuo=tasso_annuo,
                anni=anni
            )

            messaggio += f"""Durata: {anni} anni
Rata mensile: {rata_mensile:,.2f} €
Totale pagato: {totale_pagato:,.2f} €
Interessi stimati: {interessi_totali:,.2f} €

"""

        messaggio += (
            "Nota: durate più lunghe abbassano la rata mensile, "
            "ma aumentano gli interessi totali pagati nel tempo."
        )

        await update.message.reply_text(messaggio)

    except ValueError:
        await update.message.reply_text(
            "Errore nei valori inseriti.\n\n"
            "Esempio corretto:\n"
            "/scenario 200000 2.7"
        )

async def sostenibilita(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if len(context.args) < 2:
        await update.message.reply_text(
            "Formato non corretto.\n\n"
            "Usa:\n"
            "/sostenibilita REDDITO_NETTO_MENSILE RATA_MENSILE\n\n"
            "Esempio:\n"
            "/sostenibilita 3000 920"
        )
        return

    try:
        reddito_mensile = float(context.args[0])
        rata_mensile = float(context.args[1])

        if reddito_mensile <= 0 or rata_mensile <= 0:
            await update.message.reply_text(
                "Reddito mensile e rata mensile devono essere maggiori di zero."
            )
            return

        incidenza = (rata_mensile / reddito_mensile) * 100

        if incidenza <= 30:
            valutazione = "Rata sostenibile: l'incidenza sul reddito è contenuta."
        elif incidenza <= 35:
            valutazione = "Rata generalmente sostenibile, ma da valutare insieme alle altre spese mensili."
        elif incidenza <= 40:
            valutazione = "Rata impegnativa: potrebbe ridurre la flessibilità finanziaria."
        else:
            valutazione = "Rata molto impegnativa: il rapporto rata/reddito è elevato e può aumentare il rischio finanziario."

        messaggio = f"""Analisi sostenibilità rata

Reddito netto mensile: {reddito_mensile:,.0f} €
Rata mensile: {rata_mensile:,.2f} €

Incidenza rata/reddito: {incidenza:.1f}%

{valutazione}

Nota: questa valutazione è indicativa e non sostituisce l'analisi di una banca o di un consulente finanziario.
"""

        await update.message.reply_text(messaggio)

    except ValueError:
        await update.message.reply_text(
            "Errore nei valori inseriti.\n\n"
            "Esempio corretto:\n"
            "/sostenibilita 3000 920"
        )

async def profilo(update: Update, context: ContextTypes.DEFAULT_TYPE):

    try:
        if len(context.args) >= 5:
            valore_casa = float(context.args[0])
            importo_mutuo = float(context.args[1])
            tasso_annuo = float(context.args[2])
            anni = int(context.args[3])
            reddito_mensile = float(context.args[4])
        else:
            profilo_salvato = leggi_profilo_personale()

            if profilo_salvato is None:
                await update.message.reply_text(
                    "Non hai ancora salvato un profilo.\n\n"
                    "Puoi salvarlo con:\n"
                    "/salvaprofilo 250000 200000 2.7 25 3000\n\n"
                    "Oppure usare direttamente:\n"
                    "/profilo 250000 200000 2.7 25 3000"
                )
                return

            valore_casa, importo_mutuo, tasso_annuo, anni, reddito_mensile = profilo_salvato

        if valore_casa <= 0 or importo_mutuo <= 0 or tasso_annuo < 0 or anni <= 0 or reddito_mensile <= 0:
            await update.message.reply_text(
                "Valore casa, importo mutuo, durata e reddito devono essere maggiori di zero. Il tasso non può essere negativo."
            )
            return

        if importo_mutuo > valore_casa:
            await update.message.reply_text(
                "Attenzione: l'importo del mutuo non può essere superiore al valore della casa."
            )
            return

        ltv = (importo_mutuo / valore_casa) * 100
        anticipo = valore_casa - importo_mutuo

        rata_mensile, totale_pagato, interessi_totali = calcola_rata(
            importo_mutuo=importo_mutuo,
            tasso_annuo=tasso_annuo,
            anni=anni
        )

        incidenza = (rata_mensile / reddito_mensile) * 100

        punteggio = 50
        motivazioni = []

        if ltv <= 70:
            punteggio += 15
            motivazioni.append("LTV prudente.")
        elif ltv <= 80:
            punteggio += 5
            motivazioni.append("LTV nella fascia standard.")
        elif ltv <= 90:
            punteggio -= 10
            motivazioni.append("LTV alto.")
        else:
            punteggio -= 25
            motivazioni.append("LTV molto alto.")

        if incidenza <= 30:
            punteggio += 20
            motivazioni.append("Rata sostenibile rispetto al reddito.")
        elif incidenza <= 35:
            punteggio += 10
            motivazioni.append("Rata generalmente sostenibile.")
        elif incidenza <= 40:
            punteggio -= 10
            motivazioni.append("Rata impegnativa.")
        else:
            punteggio -= 25
            motivazioni.append("Rata molto impegnativa rispetto al reddito.")

        if tasso_annuo < 3:
            punteggio += 15
            motivazioni.append("Tasso mutuo conveniente.")
        elif tasso_annuo <= 4:
            motivazioni.append("Tasso mutuo intermedio.")
        else:
            punteggio -= 15
            motivazioni.append("Tasso mutuo elevato.")

        if punteggio > 100:
            punteggio = 100

        if punteggio < 0:
            punteggio = 0

        if punteggio >= 80:
            giudizio = "Profilo molto buono: la combinazione tra anticipo, rata e tasso appare favorevole."
        elif punteggio >= 60:
            giudizio = "Profilo discreto: l'acquisto può essere valutato, ma conviene confrontare più offerte di mutuo."
        elif punteggio >= 40:
            giudizio = "Profilo da valutare con attenzione: alcuni indicatori risultano impegnativi."
        else:
            giudizio = "Profilo rischioso: la combinazione tra rata, reddito o LTV appare poco favorevole."

        messaggio = f"""Analisi profilo mutuo

Valore casa: {valore_casa:,.0f} €
Importo mutuo: {importo_mutuo:,.0f} €
Anticipo necessario: {anticipo:,.0f} €

Tasso annuo: {tasso_annuo:.2f}%
Durata: {anni} anni
Reddito netto mensile: {reddito_mensile:,.0f} €

LTV: {ltv:.1f}%
Rata mensile stimata: {rata_mensile:,.2f} €
Incidenza rata/reddito: {incidenza:.1f}%

Totale pagato stimato: {totale_pagato:,.2f} €
Interessi totali stimati: {interessi_totali:,.2f} €

Punteggio profilo: {punteggio}/100

{chr(10).join(motivazioni)}

Giudizio:
{giudizio}

Nota: questa simulazione è indicativa e non sostituisce la valutazione di una banca o di un consulente finanziario.
"""

        await update.message.reply_text(messaggio)

    except ValueError:
        await update.message.reply_text(
            "Errore nei valori inseriti.\n\n"
            "Esempio corretto:\n"
            "/profilo 250000 200000 2.7 25 3000"
        )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    messaggio = """Comandi disponibili di CasaBot

/start
Avvia il bot.


/analisi
Mostra l'ultima analisi salvata nel database.

/aggiungi DATA EURIBOR TASSO_MUTUO PREZZO_MQ VALORE_CASA IMPORTO_MUTUO NOTE
Aggiunge una nuova rilevazione.
Esempio:
/aggiungi 2026-07-10 1.8 2.7 3900 250000 200000 Rilevazione con LTV 80

/salvazona ZONA PREZZO_MQ
Salva la zona di interesse e il prezzo medio al mq.
Esempio:
/salvazona Milano 5200

/miazona
Mostra la zona di interesse salvata.

/salvamercato EURIBOR TASSO_MUTUO TASSO_BCE
Salva manualmente gli indicatori di mercato.
Esempio:
/salvamercato 2.1 2.75 3.5

/mercato
Mostra gli ultimi indicatori di mercato salvati.

/salvasoglia SOGLIA
Salva la soglia dell'indice convenienza.
Esempio:
/salvasoglia 75

/miasoglia
Mostra la soglia alert salvata.

/checkalert
Verifica se l'indice convenienza ha raggiunto la soglia salvata.

/testalert
Esegue subito il controllo alert automatico, senza aspettare l'orario programmato.

/conviene
Calcola l'indice complessivo di convenienza per comprare casa usando mercato, zona e profilo salvato.

/aggiornatasso TASSO_ANNUO
Aggiorna solo il tasso del profilo salvato.
Esempio:
/aggiornatasso 2.5

/storico
Mostra le ultime rilevazioni salvate.

/ltv VALORE_CASA IMPORTO_MUTUO
Calcola il Loan To Value.
Esempio:
/ltv 250000 200000

/rata IMPORTO_MUTUO TASSO_ANNUO ANNI
Calcola la rata mensile stimata.
Esempio:
/rata 200000 2.7 25

/scenario IMPORTO_MUTUO TASSO_ANNUO
Confronta la rata su 20, 25 e 30 anni.
Esempio:
/scenario 200000 2.7

/sostenibilita REDDITO_NETTO_MENSILE RATA_MENSILE
Valuta l'incidenza della rata sul reddito.
Esempio:
/sostenibilita 3000 920

/profilo VALORE_CASA IMPORTO_MUTUO TASSO_ANNUO ANNI REDDITO_NETTO_MENSILE
Esegue un'analisi completa del profilo mutuo.
Esempio:
/profilo 250000 200000 2.7 25 3000
"""

    await update.message.reply_text(messaggio)
    
async def salvaprofilo(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if len(context.args) < 5:
        await update.message.reply_text(
            "Formato non corretto.\n\n"
            "Usa:\n"
            "/salvaprofilo VALORE_CASA IMPORTO_MUTUO TASSO_ANNUO ANNI REDDITO_NETTO_MENSILE\n\n"
            "Esempio:\n"
            "/salvaprofilo 250000 200000 2.7 25 3000"
        )
        return

    try:
        valore_casa = float(context.args[0])
        importo_mutuo = float(context.args[1])
        tasso_annuo = float(context.args[2])
        anni = int(context.args[3])
        reddito_mensile = float(context.args[4])

        if valore_casa <= 0 or importo_mutuo <= 0 or tasso_annuo < 0 or anni <= 0 or reddito_mensile <= 0:
            await update.message.reply_text(
                "Valore casa, importo mutuo, durata e reddito devono essere maggiori di zero. Il tasso non può essere negativo."
            )
            return

        if importo_mutuo > valore_casa:
            await update.message.reply_text(
                "Attenzione: l'importo del mutuo non può essere superiore al valore della casa."
            )
            return

        salva_profilo_personale(
            valore_casa=valore_casa,
            importo_mutuo=importo_mutuo,
            tasso_annuo=tasso_annuo,
            anni=anni,
            reddito_mensile=reddito_mensile
        )

        ltv = (importo_mutuo / valore_casa) * 100
        anticipo = valore_casa - importo_mutuo

        await update.message.reply_text(
            f"Profilo salvato correttamente.\n\n"
            f"Valore casa: {valore_casa:,.0f} €\n"
            f"Importo mutuo: {importo_mutuo:,.0f} €\n"
            f"Anticipo necessario: {anticipo:,.0f} €\n"
            f"LTV: {ltv:.1f}%\n"
            f"Tasso annuo: {tasso_annuo:.2f}%\n"
            f"Durata: {anni} anni\n"
            f"Reddito netto mensile: {reddito_mensile:,.0f} €"
        )

    except ValueError:
        await update.message.reply_text(
            "Errore nei valori inseriti.\n\n"
            "Esempio corretto:\n"
            "/salvaprofilo 250000 200000 2.7 25 3000"
        )

async def mioprofilo(update: Update, context: ContextTypes.DEFAULT_TYPE):

    profilo = leggi_profilo_personale()

    if profilo is None:
        await update.message.reply_text(
            "Non hai ancora salvato un profilo.\n\n"
            "Puoi salvarlo con:\n"
            "/salvaprofilo 250000 200000 2.7 25 3000"
        )
        return

    valore_casa, importo_mutuo, tasso_annuo, anni, reddito_mensile = profilo

    ltv = (importo_mutuo / valore_casa) * 100
    anticipo = valore_casa - importo_mutuo

    rata_mensile, totale_pagato, interessi_totali = calcola_rata(
        importo_mutuo=importo_mutuo,
        tasso_annuo=tasso_annuo,
        anni=anni
    )

    incidenza = (rata_mensile / reddito_mensile) * 100

    messaggio = f"""Il tuo profilo salvato

Valore casa: {valore_casa:,.0f} €
Importo mutuo: {importo_mutuo:,.0f} €
Anticipo necessario: {anticipo:,.0f} €

Tasso annuo: {tasso_annuo:.2f}%
Durata: {anni} anni
Reddito netto mensile: {reddito_mensile:,.0f} €

LTV: {ltv:.1f}%
Rata mensile stimata: {rata_mensile:,.2f} €
Incidenza rata/reddito: {incidenza:.1f}%

Totale pagato stimato: {totale_pagato:,.2f} €
Interessi totali stimati: {interessi_totali:,.2f} €
"""

    await update.message.reply_text(messaggio)

async def aggiornatasso(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if len(context.args) < 1:
        await update.message.reply_text(
            "Formato non corretto.\n\n"
            "Usa:\n"
            "/aggiornatasso TASSO_ANNUO\n\n"
            "Esempio:\n"
            "/aggiornatasso 2.5"
        )
        return

    try:
        nuovo_tasso = float(context.args[0])

        if nuovo_tasso < 0:
            await update.message.reply_text(
                "Il tasso annuo non può essere negativo."
            )
            return

        aggiornato = aggiorna_tasso_profilo(nuovo_tasso)

        if not aggiornato:
            await update.message.reply_text(
                "Non hai ancora salvato un profilo.\n\n"
                "Prima salva il profilo con:\n"
                "/salvaprofilo 250000 200000 2.7 25 3000"
            )
            return

        profilo_salvato = leggi_profilo_personale()

        valore_casa, importo_mutuo, tasso_annuo, anni, reddito_mensile = profilo_salvato

        rata_mensile, totale_pagato, interessi_totali = calcola_rata(
            importo_mutuo=importo_mutuo,
            tasso_annuo=tasso_annuo,
            anni=anni
        )

        incidenza = (rata_mensile / reddito_mensile) * 100

        await update.message.reply_text(
            f"Tasso aggiornato correttamente.\n\n"
            f"Nuovo tasso annuo: {tasso_annuo:.2f}%\n"
            f"Importo mutuo: {importo_mutuo:,.0f} €\n"
            f"Durata: {anni} anni\n\n"
            f"Nuova rata mensile stimata: {rata_mensile:,.2f} €\n"
            f"Incidenza rata/reddito: {incidenza:.1f}%\n"
            f"Interessi totali stimati: {interessi_totali:,.2f} €"
        )

    except ValueError:
        await update.message.reply_text(
            "Errore nel valore inserito.\n\n"
            "Esempio corretto:\n"
            "/aggiornatasso 2.5"
        )
async def salvazona(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if len(context.args) < 2:
        await update.message.reply_text(
            "Formato non corretto.\n\n"
            "Usa:\n"
            "/salvazona ZONA PREZZO_MQ\n\n"
            "Esempio:\n"
            "/salvazona Milano 5200"
        )
        return

    try:
        prezzo_mq = float(context.args[-1])
        zona_interesse = " ".join(context.args[:-1])

        if prezzo_mq <= 0:
            await update.message.reply_text(
                "Il prezzo medio al mq deve essere maggiore di zero."
            )
            return

        salva_zona_interesse(
            zona_interesse=zona_interesse,
            prezzo_mq=prezzo_mq
        )

        await update.message.reply_text(
            f"Zona salvata correttamente.\n\n"
            f"Zona di interesse: {zona_interesse}\n"
            f"Prezzo medio case: {prezzo_mq:,.0f} €/mq"
        )

    except ValueError:
        await update.message.reply_text(
            "Errore nel prezzo medio al mq.\n\n"
            "Esempio corretto:\n"
            "/salvazona Milano 5200"
        )


async def miazona(update: Update, context: ContextTypes.DEFAULT_TYPE):

    zona = leggi_zona_interesse()

    if zona is None:
        await update.message.reply_text(
            "Non hai ancora salvato una zona di interesse.\n\n"
            "Puoi salvarla con:\n"
            "/salvazona Milano 5200"
        )
        return

    zona_interesse, prezzo_mq = zona

    await update.message.reply_text(
        f"La tua zona di interesse\n\n"
        f"Zona: {zona_interesse}\n"
        f"Prezzo medio case: {prezzo_mq:,.0f} €/mq"
    )

async def salvamercato(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if len(context.args) < 3:
        await update.message.reply_text(
            "Formato non corretto.\n\n"
            "Usa:\n"
            "/salvamercato EURIBOR TASSO_MUTUO TASSO_BCE\n\n"
            "Esempio:\n"
            "/salvamercato 2.1 2.75 3.5"
        )
        return

    try:
        euribor = float(context.args[0])
        tasso_mutuo = float(context.args[1])
        tasso_bce = float(context.args[2])

        if euribor < 0 or tasso_mutuo < 0 or tasso_bce < 0:
            await update.message.reply_text(
                "I valori di Euribor, tasso mutuo e tasso BCE non possono essere negativi."
            )
            return

        salva_indicatori_mercato(
            euribor=euribor,
            tasso_mutuo=tasso_mutuo,
            tasso_bce=tasso_bce
        )

        await update.message.reply_text(
            f"Indicatori di mercato salvati correttamente.\n\n"
            f"Euribor: {euribor:.2f}%\n"
            f"Tasso mutuo medio: {tasso_mutuo:.2f}%\n"
            f"Tasso BCE: {tasso_bce:.2f}%"
        )

    except ValueError:
        await update.message.reply_text(
            "Errore nei valori inseriti.\n\n"
            "Esempio corretto:\n"
            "/salvamercato 2.1 2.75 3.5"
        )


async def mercato(update: Update, context: ContextTypes.DEFAULT_TYPE):

    ultimo_mercato = leggi_ultimo_mercato()

    if ultimo_mercato is None:
        await update.message.reply_text(
            "Non hai ancora salvato indicatori di mercato.\n\n"
            "Puoi farlo con:\n"
            "/salvamercato 2.1 2.75 3.5"
        )
        return

    data, euribor, tasso_mutuo, tasso_bce = ultimo_mercato

    await update.message.reply_text(
        f"Ultimi indicatori di mercato\n\n"
        f"Data rilevazione: {data}\n"
        f"Euribor: {euribor:.2f}%\n"
        f"Tasso mutuo medio: {tasso_mutuo:.2f}%\n"
        f"Tasso BCE: {tasso_bce:.2f}%"
    )

async def conviene(update: Update, context: ContextTypes.DEFAULT_TYPE):

    ultimo_mercato = leggi_ultimo_mercato()
    zona = leggi_zona_interesse()
    profilo_salvato = leggi_profilo_personale()

    if ultimo_mercato is None:
        await update.message.reply_text(
            "Mi mancano gli indicatori di mercato.\n\n"
            "Salvali con:\n"
            "/salvamercato 2.1 2.75 3.5"
        )
        return

    if zona is None:
        await update.message.reply_text(
            "Mi manca la zona di interesse.\n\n"
            "Salvala con:\n"
            "/salvazona Milano 5200"
        )
        return

    if profilo_salvato is None:
        await update.message.reply_text(
            "Mi manca il tuo profilo mutuo.\n\n"
            "Salvalo con:\n"
            "/salvaprofilo 250000 200000 2.7 25 3000"
        )
        return

    data_mercato, euribor, tasso_mutuo, tasso_bce = ultimo_mercato
    zona_interesse, prezzo_mq = zona
    valore_casa, importo_mutuo, tasso_annuo, anni, reddito_mensile = profilo_salvato

    ltv = (importo_mutuo / valore_casa) * 100

    rata_mensile, totale_pagato, interessi_totali = calcola_rata(
        importo_mutuo=importo_mutuo,
        tasso_annuo=tasso_mutuo,
        anni=anni
    )

    incidenza = (rata_mensile / reddito_mensile) * 100

    punteggio, motivazioni = calcola_punteggio(
        euribor=euribor,
        tasso_mutuo=tasso_mutuo,
        prezzo_mq=prezzo_mq,
        ltv=ltv
    )
    ultimi_due = leggi_ultimi_due_mercato()

    if len(ultimi_due) >= 2:
        ultimo = ultimi_due[0]
        precedente = ultimi_due[1]

    _, euribor_ultimo, mutuo_ultimo, bce_ultimo = ultimo
    _, euribor_prec, mutuo_prec, bce_prec = precedente

    if euribor_ultimo < euribor_prec:
        punteggio += 5
        motivazioni.append("Euribor in calo rispetto alla rilevazione precedente.")
    elif euribor_ultimo > euribor_prec:
        punteggio -= 5
        motivazioni.append("Euribor in aumento rispetto alla rilevazione precedente.")

    if mutuo_ultimo < mutuo_prec:
        punteggio += 5
        motivazioni.append("Tasso mutuo medio in calo.")
    elif mutuo_ultimo > mutuo_prec:
        punteggio -= 5
        motivazioni.append("Tasso mutuo medio in aumento.")

    if incidenza <= 30:
        punteggio += 10
        motivazioni.append("Rata sostenibile rispetto al reddito.")
    elif incidenza <= 35:
        punteggio += 5
        motivazioni.append("Rata generalmente sostenibile.")
    elif incidenza <= 40:
        punteggio -= 10
        motivazioni.append("Rata impegnativa rispetto al reddito.")
    else:
        punteggio -= 25
        motivazioni.append("Rata molto impegnativa rispetto al reddito.")

    if tasso_bce <= 3:
        punteggio += 5
        motivazioni.append("Tasso BCE su livelli relativamente favorevoli.")
    elif tasso_bce >= 4:
        punteggio -= 5
        motivazioni.append("Tasso BCE ancora elevato.")

    if punteggio > 100:
        punteggio = 100

    if punteggio < 0:
        punteggio = 0

    if punteggio >= 80:
        giudizio = "Momento favorevole: le condizioni appaiono buone, soprattutto se trovi un immobile coerente con il budget."
    elif punteggio >= 65:
        giudizio = "Momento discreto: può avere senso valutare offerte concrete e confrontare più banche."
    elif punteggio >= 50:
        giudizio = "Momento neutro: meglio monitorare ancora tassi, prezzi e sostenibilità della rata."
    else:
        giudizio = "Momento poco favorevole: conviene attendere o rivedere importo mutuo, zona o durata."

    messaggio = f"""Indice convenienza acquisto casa

Data mercato: {data_mercato}
Zona: {zona_interesse}

Euribor: {euribor:.2f}%
Tasso mutuo medio: {tasso_mutuo:.2f}%
Tasso BCE: {tasso_bce:.2f}%
Prezzo medio zona: {prezzo_mq:,.0f} €/mq

Valore casa: {valore_casa:,.0f} €
Importo mutuo: {importo_mutuo:,.0f} €
LTV: {ltv:.1f}%

Rata stimata: {rata_mensile:,.2f} €
Incidenza rata/reddito: {incidenza:.1f}%

Indice convenienza: {punteggio}/100

{chr(10).join(motivazioni)}

Valutazione:
{giudizio}

Nota: questa valutazione è indicativa e non sostituisce il confronto con banca, mediatore creditizio o consulente finanziario.
"""

    await update.message.reply_text(messaggio)

async def aggiornaprezzozona(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if len(context.args) < 1:
        await update.message.reply_text(
            "Formato non corretto.\n\n"
            "Usa:\n"
            "/aggiornaprezzozona PREZZO_MQ\n\n"
            "Esempio:\n"
            "/aggiornaprezzozona 5000"
        )
        return

    try:
        prezzo_mq = float(context.args[0])

        if prezzo_mq <= 0:
            await update.message.reply_text(
                "Il prezzo medio al mq deve essere maggiore di zero."
            )
            return

        aggiornato = aggiorna_prezzo_zona(prezzo_mq)

        if not aggiornato:
            await update.message.reply_text(
                "Non hai ancora salvato una zona.\n\n"
                "Prima usa:\n"
                "/salvazona Milano 5200"
            )
            return

        zona = leggi_zona_interesse()
        zona_interesse, prezzo_mq_salvato = zona

        await update.message.reply_text(
            f"Prezzo zona aggiornato correttamente.\n\n"
            f"Zona: {zona_interesse}\n"
            f"Nuovo prezzo medio: {prezzo_mq_salvato:,.0f} €/mq"
        )

    except ValueError:
        await update.message.reply_text(
            "Errore nel valore inserito.\n\n"
            "Esempio corretto:\n"
            "/aggiornaprezzozona 5000"
        )

async def storicomercato(update: Update, context: ContextTypes.DEFAULT_TYPE):

    dati = leggi_storico_mercato()

    if not dati:
        await update.message.reply_text(
            "Non ci sono ancora indicatori di mercato salvati."
        )
        return

    messaggio = "Storico mercato\n\n"

    for data, euribor, tasso_mutuo, tasso_bce in dati:
        messaggio += (
            f"Data: {data}\n"
            f"Euribor: {euribor:.2f}%\n"
            f"Tasso mutuo medio: {tasso_mutuo:.2f}%\n"
            f"Tasso BCE: {tasso_bce:.2f}%\n\n"
        )

    await update.message.reply_text(messaggio)

async def trendmercato(update: Update, context: ContextTypes.DEFAULT_TYPE):

    dati = leggi_ultimi_due_mercato()

    if len(dati) < 2:
        await update.message.reply_text(
            "Servono almeno due rilevazioni di mercato per calcolare il trend."
        )
        return

    ultimo = dati[0]
    precedente = dati[1]

    data_ultimo, euribor_ultimo, mutuo_ultimo, bce_ultimo = ultimo
    data_prec, euribor_prec, mutuo_prec, bce_prec = precedente

    diff_euribor = euribor_ultimo - euribor_prec
    diff_mutuo = mutuo_ultimo - mutuo_prec
    diff_bce = bce_ultimo - bce_prec

    def descrivi_trend(diff):
        if diff < 0:
            return "in calo"
        elif diff > 0:
            return "in aumento"
        else:
            return "stabile"

    messaggio = f"""Trend mercato

Confronto:
{data_prec} → {data_ultimo}

Euribor: {descrivi_trend(diff_euribor)} ({diff_euribor:+.2f} punti)
Tasso mutuo medio: {descrivi_trend(diff_mutuo)} ({diff_mutuo:+.2f} punti)
Tasso BCE: {descrivi_trend(diff_bce)} ({diff_bce:+.2f} punti)
"""

    await update.message.reply_text(messaggio)

async def aggiornamercato(update: Update, context: ContextTypes.DEFAULT_TYPE):

    try:
        euribor = recupera_euribor()
        tasso_bce = recupera_tasso_bce()
        tasso_mutuo = recupera_tasso_mutuo_medio()

        salva_indicatori_mercato(
            euribor=euribor,
            tasso_mutuo=tasso_mutuo,
            tasso_bce=tasso_bce
        )

        await update.message.reply_text(
            f"Mercato aggiornato automaticamente.\n\n"
            f"Euribor: {euribor:.2f}%\n"
            f"Tasso mutuo medio: {tasso_mutuo:.2f}%\n"
            f"Tasso BCE: {tasso_bce:.2f}%\n\n"
            f"Fonti:\n"
            f"- Tasso mutuo medio: ECB Data Portal\n"
            f"- Euribor 3 mesi: ECB Data Portal\n"
            f"- Tasso BCE: ECB Data Portal"
)

    except Exception as errore:
        await update.message.reply_text(
            "Non sono riuscito ad aggiornare automaticamente il mercato.\n\n"
            f"Dettaglio errore:\n{errore}\n\n"
            "Per ora puoi continuare ad aggiornare manualmente con:\n"
            "/salvamercato 2.1 2.75 3.5"
        )

async def salvasoglia(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if len(context.args) < 1:
        await update.message.reply_text(
            "Formato non corretto.\n\n"
            "Usa:\n"
            "/salvasoglia SOGLIA\n\n"
            "Esempio:\n"
            "/salvasoglia 75"
        )
        return

    try:
        soglia = int(context.args[0])

        if soglia < 0 or soglia > 100:
            await update.message.reply_text(
                "La soglia deve essere un numero intero tra 0 e 100."
            )
            return

        salva_soglia_alert(soglia)

        await update.message.reply_text(
            f"Soglia alert salvata correttamente.\n\n"
            f"Soglia indice convenienza: {soglia}/100"
        )

    except ValueError:
        await update.message.reply_text(
            "Errore nel valore inserito.\n\n"
            "La soglia deve essere un numero intero.\n\n"
            "Esempio corretto:\n"
            "/salvasoglia 75"
        )

async def miasoglia(update: Update, context: ContextTypes.DEFAULT_TYPE):

    soglia = leggi_soglia_alert()

    if soglia is None:
        await update.message.reply_text(
            "Non hai ancora salvato una soglia alert.\n\n"
            "Puoi salvarla con:\n"
            "/salvasoglia 75"
        )
        return

    await update.message.reply_text(
        f"La tua soglia alert è: {soglia}/100"
    )

async def checkalert(update: Update, context: ContextTypes.DEFAULT_TYPE):

    soglia = leggi_soglia_alert()

    if soglia is None:
        await update.message.reply_text(
            "Non hai ancora salvato una soglia alert.\n\n"
            "Puoi salvarla con:\n"
            "/salvasoglia 75"
        )
        return

    risultato = calcola_indice_convenienza()

    if not risultato["ok"]:
        await update.message.reply_text(
            f"Non posso calcolare l'alert.\n\n{risultato['errore']}"
        )
        return

    punteggio = risultato["punteggio"]
    giudizio = risultato["giudizio"]

    if punteggio >= soglia:
        esito = (
            "Condizione raggiunta.\n"
            "Può avere senso valutare offerte concrete di mutuo o monitorare immobili interessanti."
        )
    else:
        esito = (
            "Condizione non ancora raggiunta.\n"
            "Conviene continuare a monitorare mercato, zona e sostenibilità della rata."
        )

    messaggio = f"""Check alert acquisto casa

Indice convenienza: {punteggio}/100
Soglia impostata: {soglia}/100

{esito}

Valutazione:
{giudizio}

Dati principali:
Euribor: {risultato['euribor']:.2f}%
Tasso mutuo medio: {risultato['tasso_mutuo']:.2f}%
Tasso BCE: {risultato['tasso_bce']:.2f}%
Zona: {risultato['zona_interesse']}
Prezzo medio zona: {risultato['prezzo_mq']:,.0f} €/mq
LTV: {risultato['ltv']:.1f}%
Rata stimata: {risultato['rata_mensile']:,.2f} €
Incidenza rata/reddito: {risultato['incidenza']:.1f}%
"""

    await update.message.reply_text(messaggio)

def calcola_indice_convenienza():

    ultimo_mercato = leggi_ultimo_mercato()
    zona = leggi_zona_interesse()
    profilo_salvato = leggi_profilo_personale()

    if ultimo_mercato is None:
        return {
            "ok": False,
            "errore": "Mi mancano gli indicatori di mercato. Usa /aggiornamercato oppure /salvamercato."
        }

    if zona is None:
        return {
            "ok": False,
            "errore": "Mi manca la zona di interesse. Usa /salvazona Milano 5200."
        }

    if profilo_salvato is None:
        return {
            "ok": False,
            "errore": "Mi manca il profilo mutuo. Usa /salvaprofilo 250000 200000 2.7 25 3000."
        }

    data_mercato, euribor, tasso_mutuo, tasso_bce = ultimo_mercato
    zona_interesse, prezzo_mq = zona
    valore_casa, importo_mutuo, tasso_annuo, anni, reddito_mensile = profilo_salvato

    ltv = (importo_mutuo / valore_casa) * 100

    rata_mensile, totale_pagato, interessi_totali = calcola_rata(
        importo_mutuo=importo_mutuo,
        tasso_annuo=tasso_mutuo,
        anni=anni
    )

    incidenza = (rata_mensile / reddito_mensile) * 100

    punteggio, motivazioni = calcola_punteggio(
        euribor=euribor,
        tasso_mutuo=tasso_mutuo,
        prezzo_mq=prezzo_mq,
        ltv=ltv
    )

    ultimi_due = leggi_ultimi_due_mercato()

    if len(ultimi_due) >= 2:
        ultimo = ultimi_due[0]
        precedente = ultimi_due[1]

        _, euribor_ultimo, mutuo_ultimo, bce_ultimo = ultimo
        _, euribor_prec, mutuo_prec, bce_prec = precedente

        if euribor_ultimo < euribor_prec:
            punteggio += 5
            motivazioni.append("Euribor in calo rispetto alla rilevazione precedente.")
        elif euribor_ultimo > euribor_prec:
            punteggio -= 5
            motivazioni.append("Euribor in aumento rispetto alla rilevazione precedente.")

        if mutuo_ultimo < mutuo_prec:
            punteggio += 5
            motivazioni.append("Tasso mutuo medio in calo.")
        elif mutuo_ultimo > mutuo_prec:
            punteggio -= 5
            motivazioni.append("Tasso mutuo medio in aumento.")

    if incidenza <= 30:
        punteggio += 10
        motivazioni.append("Rata sostenibile rispetto al reddito.")
    elif incidenza <= 35:
        punteggio += 5
        motivazioni.append("Rata generalmente sostenibile.")
    elif incidenza <= 40:
        punteggio -= 10
        motivazioni.append("Rata impegnativa rispetto al reddito.")
    else:
        punteggio -= 25
        motivazioni.append("Rata molto impegnativa rispetto al reddito.")

    if tasso_bce <= 3:
        punteggio += 5
        motivazioni.append("Tasso BCE su livelli relativamente favorevoli.")
    elif tasso_bce >= 4:
        punteggio -= 5
        motivazioni.append("Tasso BCE ancora elevato.")

    if punteggio > 100:
        punteggio = 100

    if punteggio < 0:
        punteggio = 0

    if punteggio >= 80:
        giudizio = "Momento favorevole: le condizioni appaiono buone, soprattutto se trovi un immobile coerente con il budget."
    elif punteggio >= 65:
        giudizio = "Momento discreto: può avere senso valutare offerte concrete e confrontare più banche."
    elif punteggio >= 50:
        giudizio = "Momento neutro: meglio monitorare ancora tassi, prezzi e sostenibilità della rata."
    else:
        giudizio = "Momento poco favorevole: conviene attendere o rivedere importo mutuo, zona o durata."

    return {
        "ok": True,
        "punteggio": punteggio,
        "giudizio": giudizio,
        "motivazioni": motivazioni,
        "data_mercato": data_mercato,
        "euribor": euribor,
        "tasso_mutuo": tasso_mutuo,
        "tasso_bce": tasso_bce,
        "zona_interesse": zona_interesse,
        "prezzo_mq": prezzo_mq,
        "valore_casa": valore_casa,
        "importo_mutuo": importo_mutuo,
        "ltv": ltv,
        "rata_mensile": rata_mensile,
        "incidenza": incidenza,
        "totale_pagato": totale_pagato,
        "interessi_totali": interessi_totali
    }                

async def controllo_alert_giornaliero(app):

    chat_id = leggi_chat_id()

    if chat_id is None:
        print("Alert giornaliero: chat_id non salvato. Usa /start su Telegram.")
        return

    soglia = leggi_soglia_alert()

    if soglia is None:
        print("Alert giornaliero: soglia non salvata. Usa /salvasoglia.")
        return

    try:
        euribor = recupera_euribor()
        tasso_bce = recupera_tasso_bce()
        tasso_mutuo = recupera_tasso_mutuo_medio()

        salva_indicatori_mercato(
            euribor=euribor,
            tasso_mutuo=tasso_mutuo,
            tasso_bce=tasso_bce
        )

        risultato = calcola_indice_convenienza()

        if not risultato["ok"]:
            print("Alert giornaliero: impossibile calcolare indice:", risultato["errore"])
            return

        punteggio = risultato["punteggio"]

        if punteggio >= soglia:
            messaggio = f"""Alert CasaBot

Indice convenienza: {punteggio}/100
Soglia impostata: {soglia}/100

Condizione raggiunta.
Può avere senso valutare offerte concrete di mutuo o monitorare immobili interessanti.

Dati principali:
Euribor: {risultato['euribor']:.2f}%
Tasso mutuo medio: {risultato['tasso_mutuo']:.2f}%
Tasso BCE: {risultato['tasso_bce']:.2f}%
Zona: {risultato['zona_interesse']}
Prezzo medio zona: {risultato['prezzo_mq']:,.0f} €/mq
LTV: {risultato['ltv']:.1f}%
Rata stimata: {risultato['rata_mensile']:,.2f} €
Incidenza rata/reddito: {risultato['incidenza']:.1f}%

Valutazione:
{risultato['giudizio']}
"""

            await app.bot.send_message(
                chat_id=chat_id,
                text=messaggio
            )

            print("Alert giornaliero inviato.")
        else:
            print(f"Alert giornaliero: indice {punteggio}/100 sotto soglia {soglia}/100.")

    except Exception as errore:
        print("Errore durante controllo alert giornaliero:", errore)

async def testalert(update: Update, context: ContextTypes.DEFAULT_TYPE):

    await update.message.reply_text(
        "Avvio controllo alert di test..."
    )

    await controllo_alert_giornaliero(context.application)

    await update.message.reply_text(
        "Controllo alert di test completato. Se la soglia è stata raggiunta, dovresti aver ricevuto un messaggio alert."
    )

async def avvia_scheduler(app):
    scheduler = AsyncIOScheduler(timezone="Europe/Rome")

    scheduler.add_job(
        controllo_alert_giornaliero,
        trigger="cron",
        hour=9,
        minute=0,
        args=[app]
    )

    scheduler.start()

    app.bot_data["scheduler"] = scheduler

    print("Scheduler avviato: controllo alert ogni giorno alle 09:00.")

def crea_telegram_app(avvia_scheduler_attivo=True):
    builder = Application.builder().token(TOKEN)

    if avvia_scheduler_attivo:
        builder = builder.post_init(avvia_scheduler)

    app = builder.build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("analisi", analisi))
    app.add_handler(CommandHandler("conviene", conviene))
    app.add_handler(CommandHandler("aggiungi", aggiungi))
    app.add_handler(CommandHandler("storico", storico))
    app.add_handler(CommandHandler("ltv", ltv))
    app.add_handler(CommandHandler("rata", rata))
    app.add_handler(CommandHandler("scenario", scenario))
    app.add_handler(CommandHandler("sostenibilita", sostenibilita))
    app.add_handler(CommandHandler("profilo", profilo))
    app.add_handler(CommandHandler("salvaprofilo", salvaprofilo))
    app.add_handler(CommandHandler("mioprofilo", mioprofilo))
    app.add_handler(CommandHandler("aggiornatasso", aggiornatasso))
    app.add_handler(CommandHandler("salvazona", salvazona))
    app.add_handler(CommandHandler("miazona", miazona))
    app.add_handler(CommandHandler("aggiornaprezzozona", aggiornaprezzozona))
    app.add_handler(CommandHandler("salvamercato", salvamercato))
    app.add_handler(CommandHandler("mercato", mercato))
    app.add_handler(CommandHandler("storicomercato", storicomercato))
    app.add_handler(CommandHandler("trendmercato", trendmercato))
    app.add_handler(CommandHandler("aggiornamercato", aggiornamercato))
    app.add_handler(CommandHandler("salvasoglia", salvasoglia))
    app.add_handler(CommandHandler("miasoglia", miasoglia))
    app.add_handler(CommandHandler("checkalert", checkalert))
    app.add_handler(CommandHandler("testalert", testalert))

    return app


if __name__ == "__main__":
    crea_database()

    app = crea_telegram_app(avvia_scheduler_attivo=True)

    print("CasaBot avviato!")

    app.run_polling()