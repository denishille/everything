#!/usr/bin/env python3
"""
Ordnet jede Mail aus posteingang.tsv einem Ziel zu und schreibt plan.json.
Veraendert nichts in Mail; das macht erst verschieben.js.

    python3 sortieren.py posteingang.tsv            # Uebersicht + plan.json
    python3 sortieren.py posteingang.tsv --zeige Papierkorb

Reihenfolge der Entscheidung:
  1. Menschen (private Adressen, Antworten, Bewerbungen, Behoerden)
     -> bleibt im Eingang, wenn juenger als ein Jahr, sonst Archivieren.
     Werden nie in den Papierkorb gelegt.
  2. Muell -> Papierkorb: Werbung, Newsletter, Social Media, Musik-Dienste
     (ausser Rechnungen und Lizenzen), Bewertungsbitten, alte Login-Codes,
     alte Paketbenachrichtigungen, Phishing.
  3. Themenordner: Reisen, Vertraege, Gesundheit, Dev, Bestellungen.
  4. Rest: juenger als 90 Tage bleibt, sonst Archivieren.

Papierkorb heisst: in Mail wiederherstellbar, bis er geleert wird.
"""

from __future__ import annotations

import argparse
import collections
import datetime as dt
import json
import re
import sys

EINGANG = "INBOX"
ARCHIV = "Archivieren"
MUELL = "Papierkorb"

PRIVAT_ANBIETER = {
    "gmx.de", "gmx.net", "web.de", "gmail.com", "googlemail.com", "icloud.com",
    "me.com", "mac.com", "t-online.de", "aol.de", "aol.com", "hotmail.de",
    "hotmail.com", "outlook.de", "outlook.com", "live.de", "yahoo.de",
    "yahoo.com", "freenet.de", "posteo.de", "mail.de", "arcor.de",
}

# Lokalteile, die nie ein Mensch sind
MASCHINE = re.compile(
    r"no-?reply|do-?not-?reply|donotreply|no_reply|noreply|newsletter|^news|"
    r"mailing|marketing|notification|notify|^info|^service|^support|^hello|"
    r"^hallo|^team|^account|security|^orders?$|bestell|versand|rechnung|"
    r"invoic|billing|mailer|^updates?$|promo|angebote|webmail|kundenservice|"
    r"kundenbetreuung|kundeninformation|kundenkonto|customer|^crew|^store|^shop|"
    r"benachrichtigung|automated|^bookings?$|sendung|paket|zustellung|abholung|"
    r"^flug|^gas$|^strom|^punkte|gutschein|^login|^mail$|^webmaster|^admin|"
    r"^contact|^kontakt$|^help|^reply|^bounce|^alerts?|^message|^unread|"
    r"stories|^express|^automated|^ea$|^sony|^adidas|^levis|^izotope|^germany|"
    r"^flightupdate|^flight\.|^postbooking|^no-answer|^expedia|^myscout|"
    r"^bildungsberatung|^anbieter\.|_at_",
    re.I,
)

# Domains, deren Absender nie ein Mensch sind, auch wenn der Lokalteil so aussieht
MASSENVERSAND = re.compile(
    r"substack|intercom|shopify|mailchimp|sendgrid|hubspot|klaviyo|"
    r"privaterelay\.appleid|(^|\.)(e|email|mail\d?|news|mailing|mailings|info|"
    r"my|txn-email\d*|send|hi|m|t|ml|planet|travel|update|event|order|"
    r"official|notifications|messages?)\.",
    re.I,
)

# Absender, deren Mails Menschen-Korrespondenz sind, auch von Firmen-Adressen
MENSCHEN_DOMAINS = {
    "klinikum-saarbruecken.de", "taod.de", "uni-mainz.de", "tsg-hoffenheim.de",
    "tsg-researchlab.de", "friedersdorf.koeln", "hildebrandtimmobilien.com",
    "e113.de", "dice.uni-duesseldorf.de", "spd.landtag-bw.de", "vfb-stuttgart.de",
    "svww.de", "dfb.de", "dfl.de", "athletia.net", "sportcast.de",
    "handball-tussies.com", "deloitte.de", "myworkday.com", "personio.de",
    "softgarden.io", "mainz05.de", "redbull.com", "2ciels.com",
    "psychotherapie-felder.de", "praxisgall.de", "odendahl-kollegen.de",
    "unimedizin-mainz.de", "med.uni-duesseldorf.de", "foncia.de", "ondemand.com",
    "dshs-koeln.de", "fastdocs.de", "nachrichten.immobilienscout24.de",
}

BEHOERDEN = re.compile(
    r"stadt-koeln\.de|justiz\.nrw\.de|(^|\.)nrw\.de$|antwerpen\.be|elster\.de|"
    r"einreiseanmeldung\.de|bafoeg|mainz\.de$|rlp\.de$|bundesagentur|"
    r"arbeitsagentur|finanzamt|rundfunkbeitrag",
    re.I,
)

PHISHING = re.compile(
    r"marinadelreytoyota|alldayshirts|heightenaccountants|drivenmembers|"
    r"spacepos|berkshireassociates|shapeamerica|azcentralcu|aisecret|shivacdn|"
    r"kühlbox|kuehlbox|erste-hilfe-set",
    re.I,
)

MUELL_DOMAINS = re.compile(
    r"instagram|facebook|linkedin|chess\.com|discord|kahoot|substack|"
    r"eventbrite|reservix|gokonfetti|evosportsfuel|teveo|esn\.com|gym-side|"
    r"8-hours|myclaw|helpmedevvon|castitreach|testtermin|anny\.co|covitester|"
    r"purplex|sae\.edu|gmx\.net$|gmxnet\.de|carhartt|kicktipp|cloudflare|"
    r"im8health|skio\.com|bryanjohnson|yestheory|teveo|nordaccount|capcut|"
    r"roblox|ubisoft|lightricks|joinclubhouse|openpetition|jungbrunnenapp|"
    r"theed\.technology|drvn30|echojay|cradleapps|mysports|tickettoaster|"
    r"zattoo|disneyplus|metin2lab|starsaccount|tipico|kahoot|make\.com|"
    r"producergrind|soundcamps|g2g\.com|whoop\.com|audible|hismileteeth|"
    r"seekdiscomfort|elveron|wimhofmethod|gorillasapp|hellofresh|"
    r"(^|\.)spotify\.com$|rover\.com|skool\.com|testflow|no-q\.info|"
    r"covidtesting|covid19center|spth\.gob|myfitnesspal|downdogapp|loox\.io|"
    r"8-hours|bryanjohnson|wunschgutschein|newsletter\.|mailing\.rewe",
    re.I,
)

MUSIK = re.compile(
    r"avid\.com|image-line|waves\.com|waves-audio|distrokid|beatstars|"
    r"artists\.spotify|fabfilter|plugin-alliance|slatedigital|soundtoys|splice|"
    r"izotope|native-instruments|uaudio|softube|sonarworks|valhalladsp|cytomic|"
    r"celemony|sonnox|audiomovers|unison\.audio|wavesfactory|arthion|"
    r"mixwiththemasters|fastspring|lalal\.ai|soundgym|inmusicbrands|"
    r"evainstruments|acustica|vochlea|synchroarts|babyaud\.io|airmusictech|"
    r"pluginboutique|focusrite|schwabedigital|noiseworksaudio|mastering\.com|"
    r"wavs\.com|ilok\.com|sendowl|mcisolutions|asteriobeats|beyerdynamic|"
    r"antares|xlnaudio|arturia|spitfire|output\.com|liquidsonics|"
    r"klemm-musik|bigbadbeats|jynmusic|filemonk|landr\.com|sellfymail|"
    r"joeysturgistones",
    re.I,
)

WERBUNG = re.compile(
    r"\d+ ?%|rabatt|\bsale\b|\bdeals?\b|gutschein|angebot|newsletter|gratis|"
    r"\bfree\b|gewinn|black friday|cyber|last chance|letzte chance|nur noch|"
    r"endet bald|ends soon|ending soon|webinar|livestream|\btipps?\b|\btips?\b|"
    r"how to|entdecke|inspiration|\bneu:|\bnew:|sichern|exklusiv|exclusive|"
    r"erlebe|discover|don.t miss|verpass|now available|jetzt verfügbar|"
    r"special offer|spar|punktestand|bonus|umfrage|survey|feedback|bewert|"
    r"wie war|ihre meinung|deine meinung|how did we do|rate your|\breview\b|"
    r"empfehl|recommend|happy holidays|frohe|weihnacht|ostern|valentin|"
    r"geschenk|gift|willkommen bei|willkommen im|welcome to|welcome,|willkommen in der|"
    r"agb|allgemeinen geschäftsbedingungen|nutzungsbedingungen|datenschutz|"
    r"privacy|terms of|was ist neu|what.s new|update ihrer|upgrade|"
    r"teste jetzt|probier|jetzt testen|trial|demo|scrollen|abo läuft ab|"
    r"auf dem laufenden|wir vermissen|we miss you|come back|zurück zu|"
    r"challenge|championship|weltmeisterschaft|live:|stream|podcast|episode|"
    r"blog|magazin|story|stories|highlights|trends?\b|kollektion|collection|"
    r"styles|outfit|look\b|neuheiten|new arrivals|drop\b|launch|countdown",
    re.I,
)

CODE_LOGIN = re.compile(
    r"code|anmeldelink|sign-?in|log-?in|anmeldung bei|neue anmeldung|"
    r"new sign|verifizier|verif|bestätigen sie ihre e-mail|bestätige deine|"
    r"e-mail-adresse bestätigen|e-mail adresse|confirm your|passwort|password|"
    r"aktivier|activat|zugriff auf ihren|neues gerät|new device|trusted device|"
    r"security alert|sicherheitswarnung|login-daten|account information|"
    r"konto-aktivität|ist dein bestätigungscode|ticket-id|anmelden|"
    r"sicherer link|magic link|sign in to|login link",
    re.I,
)

PAKET_DOMAINS = re.compile(
    r"(^|\.)dhl\.(de|com)$|dpd\.de|gls-pakete|hermes|deutschepost|ups\.com|"
    r"versand-status|lieferung\.mediamarkt|paketankuendigung",
    re.I,
)
PAKET = re.compile(
    r"sendung|paket|unterwegs|zugestellt|kommt heute|zustellung|lieferung|"
    r"geliefert|versand|shipment|shipped|out for delivery|on the way|"
    r"abgeholt|packstation|abhol|delivery|delivered|on its way|ist da\b|"
    r"retourenlabel|rücksendung.*erhalten|bald da|erreicht sie",
    re.I,
)

REISEN = re.compile(
    r"bahn\.de|deutschebahn|booking\.com|airbnb|lufthansa|condor|eurowings|"
    r"ryanair|eurostar|flixbus|expedia|gotogate|sixt|share-now|free-now|"
    r"free2move|drivalia|check24\.de$|lastminute|trivago|hrs\.|hotel|"
    r"bvg\.de|kvb|blablacar|tier\.app|lime|miles-mobility",
    re.I,
)
REISE_BETREFF = re.compile(
    r"flug|flight|check-?in|buchung|reise|trip|hotel|boarding|bahncard|"
    r"fahrkarte|ticket|reservierung|aufenthalt|stay|baggage|gepäck",
    re.I,
)

VERTRAEGE = re.compile(
    r"paypal|consorsbank|dkb|n26|traderepublic|klarna|riverty|easycredit|"
    r"sparkasse|volksbank|commerzbank|ing\.de|comdirect|vhv|allianz|huk|"
    r"ergo|axa|eon\.de|eprimo|vattenfall|telekom|ista\.com|dein-sky|"
    r"immobilienscout24|datev|sevdesk|steuerbot|finanzguru|vodafone|o2online|"
    r"1und1|rundfunk|schufa|amazon@riverty|ikk-sw|tk\.de|aok|barmer|"
    r"urbansportsclub",
    re.I,
)

GESUNDHEIT = re.compile(
    r"doctolib|novotergum|physio|praxis|psychotherap|klinik|unimedizin|"
    r"med\.uni|ouraring|samedi|cituro|somn\.io|galenus|apotheke|"
    r"zahnarzt|dkms|jameda",
    re.I,
)

DEV = re.compile(
    r"github|supabase|openai|anthropic|notion|figma|apify|scraperapi|"
    r"zoom\.us|parallels|cleverbridge|dropbox|microsoft|wetransfer|vercel|"
    r"netlify|google\.com|apple\.com|anydesk|obsidian|perplexity|"
    r"tableau|salesforce",
    re.I,
)

BESTELL_BETREFF = re.compile(
    r"bestellung|bestell|order|rechnung|invoice|receipt|quittung|kauf|"
    r"purchase|lizenz|license|licence|serial|retoure|rücksendung|rückgabe|"
    r"erstattung|refund|gutschrift|zahlung|payment|abo\b|subscription|"
    r"download|your downloads|key\b",
    re.I,
)

ANTWORT = re.compile(r"^\s*(re|aw|wg|fwd?|antw)\s*:", re.I)

ADRESSE = re.compile(r"<?([\w.+'-]+@[\w.-]+)>?")


def zerlege(absender: str):
    m = ADRESSE.search(absender)
    adresse = (m.group(1) if m else absender).lower().strip()
    lokal, _, domain = adresse.partition("@")
    # Apple "E-Mail-Adresse verbergen": info_at_make_com_xyz@privaterelay...
    # traegt die echte Absenderdomain im Lokalteil.
    if "privaterelay" in domain and "_at_" in lokal:
        echt = lokal.split("_at_", 1)[1].rsplit("_", 2)[0]
        domain = echt.replace("_", ".")
    return adresse, lokal, domain


FIRMEN = [PHISHING, MUSIK, MUELL_DOMAINS, PAKET_DOMAINS, REISEN, VERTRAEGE, GESUNDHEIT, DEV]


def ist_mensch(lokal: str, domain: str, betreff: str) -> bool:
    if MASSENVERSAND.search(domain) or MASCHINE.search(lokal):
        return False
    if any(domain == d or domain.endswith("." + d) for d in MENSCHEN_DOMAINS):
        return True
    if domain in PRIVAT_ANBIETER:
        return True
    if ANTWORT.match(betreff):
        return True
    # vorname.nachname@firma.de -- aber nicht bei bekannten Firmen und nicht,
    # wenn der Betreff nach Werbung aussieht
    if any(r.search(domain) for r in FIRMEN) or WERBUNG.search(betreff):
        return False
    return bool(re.fullmatch(r"[a-z]+[._][a-z]+\d*", lokal))


def entscheide(datum: str, absender: str, betreff: str, heute: dt.date):
    adresse, lokal, domain = zerlege(absender)
    try:
        alter = (heute - dt.date.fromisoformat(datum)).days
    except ValueError:
        alter = 0
    voll = f"{absender} {domain}"

    if PHISHING.search(voll) or PHISHING.search(betreff):
        return MUELL, "Phishing"

    if BEHOERDEN.search(domain) or ist_mensch(lokal, domain, betreff):
        return (EINGANG if alter <= 365 else ARCHIV), "Mensch/Behörde"

    if re.match(r"(newsletter|news)\b", lokal) or (
        domain.endswith("beach-volleyball.de") and lokal == "info"
    ) or re.search(r"testergebnis|covid|pcr[- ]test|sars-cov", betreff, re.I):
        return MUELL, "Werbung"

    if MUSIK.search(domain):
        if BESTELL_BETREFF.search(betreff) and not WERBUNG.search(betreff):
            return "Bestellungen", "Musik-Kauf"
        return MUELL, "Musik"

    if MUELL_DOMAINS.search(domain):
        if re.search(r"bestellung|order|ticket|rechnung|receipt", betreff, re.I) and not (
            WERBUNG.search(betreff) or PAKET.search(betreff)
        ):
            return "Bestellungen", "Kauf"
        return MUELL, "Social/Werbung"

    if CODE_LOGIN.search(betreff) and alter > 14:
        return MUELL, "alter Code/Login"

    if PAKET_DOMAINS.search(domain) or (
        PAKET.search(betreff) and not re.search(r"rechnung|invoice", betreff, re.I)
    ):
        return (EINGANG if alter <= 14 else MUELL), "Paketinfo"

    if WERBUNG.search(betreff):
        return MUELL, "Werbung"

    if REISEN.search(domain) or (
        REISE_BETREFF.search(betreff) and re.search(r"flug|flight|bahn|hotel", betreff + domain, re.I)
    ):
        return "Reisen", "Reise"

    if VERTRAEGE.search(domain):
        return "Verträge", "Vertrag/Finanzen"

    if GESUNDHEIT.search(domain):
        return "Gesundheit", "Gesundheit"

    if DEV.search(domain):
        return ("Dev" if alter <= 365 else MUELL), "Dev"

    if BESTELL_BETREFF.search(betreff):
        return "Bestellungen", "Kauf"

    return (EINGANG if alter <= 90 else ARCHIV), "unbekannt"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("tsv")
    p.add_argument("--plan", default="plan.json")
    p.add_argument("--zeige", help="alle Mails dieses Ziels auflisten")
    p.add_argument("--grund", help="nur Mails mit diesem Grund auflisten")
    a = p.parse_args()

    heute = dt.date.today()
    plan = {}
    nach_ziel = collections.defaultdict(list)
    with open(a.tsv, encoding="utf-8") as f:
        next(f)
        for zeile in f:
            teile = zeile.rstrip("\n").split("\t")
            if len(teile) < 5:
                continue
            mid, datum, _gelesen, absender, betreff = teile[:5]
            ziel, grund = entscheide(datum, absender, betreff, heute)
            nach_ziel[ziel].append((datum, grund, absender, betreff))
            if ziel != EINGANG:
                plan[mid] = ziel

    with open(a.plan, "w", encoding="utf-8") as f:
        json.dump(plan, f, ensure_ascii=False)

    gesamt = sum(len(v) for v in nach_ziel.values())
    print(f"{gesamt} Mails im Eingang")
    for ziel, liste in sorted(nach_ziel.items(), key=lambda x: -len(x[1])):
        gruende = collections.Counter(g for _, g, _, _ in liste)
        print(f"  {ziel:14s} {len(liste):5d}   " +
              ", ".join(f"{g} {n}" for g, n in gruende.most_common()))
    print(f"\n{len(plan)} Mails würden verschoben. Plan: {a.plan}")

    if a.zeige:
        for datum, grund, absender, betreff in sorted(nach_ziel.get(a.zeige, []), reverse=True):
            if a.grund and grund != a.grund:
                continue
            print(f"{datum}  {grund[:12]:12s}  {zerlege(absender)[0][:40]:40s}  {betreff[:70]}")


if __name__ == "__main__":
    sys.exit(main())
