import requests
import xml.etree.ElementTree as ET


def recupera_euribor():
    """
    Recupera dall'ECB Data Portal l'ultimo valore disponibile
    dell'Euribor 3 mesi.

    Serie ECB:
    FM.M.U2.EUR.RT.MM.EURIBOR3MD_.HSTA
    """

    url = (
        "https://data-api.ecb.europa.eu/service/data/"
        "FM/M.U2.EUR.RT.MM.EURIBOR3MD_.HSTA"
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
        raise Exception("Non sono riuscito a trovare il valore Euribor nella risposta ECB.")

    return float(valore)