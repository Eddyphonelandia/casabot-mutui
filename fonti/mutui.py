import requests
import xml.etree.ElementTree as ET


def recupera_tasso_mutuo_medio():
    """
    Recupera dall'ECB Data Portal l'ultimo valore disponibile
    del costo del credito per famiglie per acquisto casa,
    area euro, nuova produzione.

    Serie ECB:
    MIR.M.U2.B.A2C.AM.R.A.2250.EUR.N
    """

    url = (
        "https://data-api.ecb.europa.eu/service/data/"
        "MIR/M.U2.B.A2C.AM.R.A.2250.EUR.N"
        "?lastNObservations=1"
    )

    response = requests.get(url, timeout=15)
    response.raise_for_status()

    root = ET.fromstring(response.content)

    valore = None

    for elem in root.iter():
        if elem.tag.endswith("ObsValue"):
            valore = elem.attrib.get("value")
            break

    if valore is None:
        raise Exception("Non sono riuscito a trovare il valore del tasso mutuo nella risposta ECB.")

    return float(valore)