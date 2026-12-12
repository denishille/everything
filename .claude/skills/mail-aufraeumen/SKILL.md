---
name: mail-aufraeumen
description: Räumt Denis' Postfach in Apple Mail auf (GMX-Konto denis.hille@gmx.de, in Mail "Gmx") – jede Mail im Eingang wird einzeln eingeordnet, Werbung und Müll gehen in den Papierkorb, der Rest in Themenordner oder ins Archiv. MUSS verwendet werden, wenn Denis sinngemäß sagt "räum meine Mails auf", "Postfach aufräumen", "GMX ist voll", "da ist wieder so viel Müll drin", "Mailcleaner", "sortier meine Mails" oder "aufräumen" im Zusammenhang mit E-Mails. Auch für Nachläufe ("nochmal drüber", "was ist seit dem letzten Mal dazugekommen") und für Fragen, wo eine Mail gelandet ist. Nicht für das Umstellen von Mailadressen bei Diensten und nicht für Gmail.
---

# Mail aufräumen

Das Werkzeug liegt im Repository `denishille/Mailcleaner`. Es arbeitet über
Apple Mail auf Denis' Mac, nicht über GMX im Browser. Jede Verschiebung
synchronisiert Mail per IMAP zu GMX zurück.

## Wo es laufen muss

Nur auf dem Mac. Apple Mail gibt es nirgends sonst.

- Läuft die Sitzung lokal auf dem Mac: direkt loslegen.
- Läuft sie in der Cloud: den Mac über Remote Control anhängen
  (`list_computer_folders`, dann `request_computer_folder`) und alle Befehle
  mit `_host` dort ausführen. Geht das nicht, Denis sagen, dass es nur auf dem
  Mac geht, und nicht weiter versuchen.

Projektordner auf dem Mac: `~/Documents/Apps/Mailcleaner`. Fehlt er, dort
`git clone https://github.com/denishille/Mailcleaner` ausführen.

## Ablauf

Alle Befehle im Projektordner. Denis will nicht für jeden Schritt gefragt
werden: den Ablauf ohne Rückfragen durchziehen und erst am Ende berichten.

1. **Posteingang exportieren.** Liest nur.
   ```bash
   osascript -l JavaScript exportieren.js posteingang.tsv Gmx
   ```
   Beim ersten Mal fragt macOS, ob das Programm Mail steuern darf. Denis muss
   das einmal bestätigen.

2. **Plan erstellen und prüfen.** Verändert nichts in Mail.
   ```bash
   python3 sortieren.py posteingang.tsv
   python3 sortieren.py posteingang.tsv --zeige Papierkorb
   python3 sortieren.py posteingang.tsv --zeige INBOX
   python3 sortieren.py posteingang.tsv --zeige Archivieren --grund unbekannt
   ```
   Die Listen selbst durchlesen, nicht nur die Zahlen. Achten auf:
   - **Falsch im Papierkorb:** Rechnungen, Verträge, Lizenzen, Bank, Behörden,
     Mails von Menschen. Absender in die passende Liste oben in
     `sortieren.py` eintragen (`MENSCHEN_DOMAINS`, `VERTRAEGE`, `BEHOERDEN` …).
   - **Müll, der liegen bleibt:** Newsletter oder Werbung im Eingang oder unter
     "unbekannt". Domain in `MUELL_DOMAINS` oder `MUSIK` eintragen.
   - Danach Schritt 2 wiederholen, bis die Listen stimmen.

3. **Trockenlauf.** Zeigt Mengen je Ziel und fehlende Ordner.
   ```bash
   osascript -l JavaScript verschieben.js plan.json Gmx
   ```
   Fehlt ein Ordner, Denis bitten, ihn in Mail unter dem Konto Gmx anzulegen.
   Keine Ordner selbst anlegen.

4. **Ausführen.** Bei mehr als etwa 200 Mails im Hintergrund starten und das
   Log lesen, sonst direkt.
   ```bash
   osascript -l JavaScript verschieben.js plan.json Gmx --apply > /tmp/verschieben.log 2>&1
   ```
   Fertig ist es, wenn im Log `Fertig. N Nachrichten verschoben.` steht.

5. **Listen sichern.** Wurde `sortieren.py` geändert: committen und pushen,
   damit der nächste Lauf die neuen Absender kennt. `posteingang.tsv`,
   `plan.json` und `regeln.json` enthalten Postfachdaten und werden nie
   committet; sie stehen in der `.gitignore`.

## Wohin was geht

| Ziel | Was |
|---|---|
| bleibt im Eingang | Mails von Menschen aus dem letzten Jahr, Paketinfos der letzten zwei Wochen, Unbekanntes der letzten 90 Tage |
| Archivieren | ältere Mails von Menschen und älteres Unbekanntes |
| Papierkorb | Werbung, Newsletter, Social Media, Musik-Dienste außer Käufen und Lizenzen, Bewertungsbitten, alte Codes und Logins, alte Paketinfos, Phishing |
| Bestellungen, Reisen, Verträge, Gesundheit, Dev | nach Absender und Betreff |

Denis' Vorgaben, die feststehen:
- LinkedIn, Cloudflare, alles von Musik-Diensten und IM8 kommen weg.
- Musik-Käufe und Plugin-Lizenzen bleiben, in `Bestellungen`.
- Mails von Menschen kommen nie in den Papierkorb.

## Was nie passiert

- **Papierkorb nicht leeren** und nichts endgültig löschen. Das macht Denis
  selbst in Mail per Rechtsklick auf den Papierkorb. Im Bericht erwähnen, wie
  viel dort liegt, wenn GMX über vollen Speicher klagt.
- Keine Mail-Regeln in Mail anlegen, keine Ordner anlegen.
- Keine Mail-Inhalte lesen oder irgendwohin schicken. Gearbeitet wird nur mit
  Absender, Betreff und Datum.

## Bericht an Denis

Kurz, auf Deutsch, ohne Fachbegriffe:
- eine Zeile, wie viele Mails verschoben wurden und wie viele noch im Eingang
  liegen,
- eine kleine Tabelle Ziel → Anzahl,
- welche Absender neu in die Listen gekommen sind,
- Fehler aus dem Log, falls welche da sind.

## Ältere Werkzeuge im Repository

- `bestandsaufnahme.py` liest Mails Index direkt und braucht dafür
  Festplattenvollzugriff. Nur für eine Gesamtübersicht über alle Ordner.
- `aufraeumen.js` mit `regeln.json` sortiert nach festen Absenderregeln. Für
  ein gründliches Aufräumen ist der Ablauf oben besser, weil er jede Mail
  einzeln einordnet.
