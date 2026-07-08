import requests
import xml.etree.ElementTree as ET


def recupera_tasso_bce():
    """
    Recupera dall'ECB Data Portal l'ultimo valore disponibile
    del tasso BCE sulle operazioni di rifinanziamento principali.

    Serie ECB:
    FM.D.U2.EUR.4F.KR.MRR_FR.LEV
    """

    url = (
        "https://data-api.ecb.europa.eu/service/data/"
        "FM/D.U2.EUR.4F.KR.MRR_FR.LEV"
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
        raise Exception("Non sono riuscito a trovare il valore del tasso BCE nella risposta ECB.")

    return float(valore)