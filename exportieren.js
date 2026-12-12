#!/usr/bin/env osascript -l JavaScript
//
// Liest den Posteingang aus Apple Mail und schreibt pro Nachricht eine Zeile:
// ID, Datum, gelesen, Absender, Betreff. Veraendert nichts.
//
//   osascript -l JavaScript exportieren.js posteingang.tsv [Konto]
//
// Die ID ist Mails eigene Nachrichten-ID; verschieben.js findet die
// Nachricht darueber wieder.

ObjC.import('Foundation');

function schreibDatei(pfad, text) {
  const s = $.NSString.alloc.initWithUTF8String(text);
  const ok = s.writeToFileAtomicallyEncodingError(
    $.NSString.alloc.initWithUTF8String(pfad).stringByExpandingTildeInPath,
    true, $.NSUTF8StringEncoding, null
  );
  if (!ok) throw new Error(`Kann ${pfad} nicht schreiben.`);
}

function sauber(text) {
  return String(text || '').replace(/[\t\r\n]+/g, ' ').trim();
}

function run(argv) {
  const ziel = argv[0] || 'posteingang.tsv';
  const nurKonto = argv[1] || null;
  const Mail = Application('Mail');
  const zeilen = ['id\tdatum\tgelesen\tabsender\tbetreff'];

  for (const konto of Mail.accounts()) {
    if (nurKonto && konto.name() !== nurKonto) continue;
    let eingang;
    try {
      eingang = konto.mailboxes.byName('INBOX');
      eingang.name();
    } catch (e) {
      continue;
    }
    // Alle Eigenschaften in je einem Apple Event holen, sonst dauert es ewig.
    const msgs = eingang.messages;
    const ids = msgs.id();
    const daten = msgs.dateReceived();
    const gelesen = msgs.readStatus();
    const absender = msgs.sender();
    const betreff = msgs.subject();
    for (let i = 0; i < ids.length; i++) {
      zeilen.push([
        ids[i],
        daten[i] ? daten[i].toISOString().slice(0, 10) : '',
        gelesen[i] ? '1' : '0',
        sauber(absender[i]),
        sauber(betreff[i]),
      ].join('\t'));
    }
  }

  schreibDatei(ziel, zeilen.join('\n') + '\n');
  console.log(`${zeilen.length - 1} Nachrichten nach ${ziel} geschrieben.`);
}
