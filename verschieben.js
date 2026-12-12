#!/usr/bin/env osascript -l JavaScript
//
// Fuehrt plan.json aus sortieren.py aus: verschiebt jede Nachricht aus dem
// Posteingang in ihr Zielpostfach. Loescht nichts endgueltig; "Papierkorb"
// ist Mails Papierkorb und bleibt wiederherstellbar, bis er geleert wird.
//
//   osascript -l JavaScript verschieben.js plan.json Gmx           # Trockenlauf
//   osascript -l JavaScript verschieben.js plan.json Gmx --apply   # verschiebt

ObjC.import('Foundation');

const PAPIERKORB = ['papierkorb', 'gelöscht', 'gelöschte objekte', 'trash', 'deleted messages'];

function schluessel(text) {
  return String(text).normalize('NFC').toLowerCase();
}

function liesDatei(pfad) {
  const absolut = $.NSString.alloc.initWithUTF8String(pfad).stringByExpandingTildeInPath;
  const inhalt = $.NSString.stringWithContentsOfFileEncodingError(absolut, $.NSUTF8StringEncoding, null);
  if (!inhalt || !inhalt.js) throw new Error(`Kann ${pfad} nicht lesen.`);
  return inhalt.js;
}

function findePostfach(konto, gesucht) {
  const ziel = schluessel(gesucht);
  const namen = PAPIERKORB.includes(ziel) ? PAPIERKORB : [ziel];
  const alle = konto.mailboxes();
  for (const name of namen) {
    for (const mb of alle) {
      try {
        if (schluessel(mb.name()) === name) return mb;
      } catch (e) {}
    }
  }
  return null;
}

function run(argv) {
  const planDatei = argv.find(a => !a.startsWith('--')) || 'plan.json';
  const kontoName = argv.filter(a => !a.startsWith('--'))[1] || 'Gmx';
  const scharf = argv.includes('--apply');
  const plan = JSON.parse(liesDatei(planDatei));

  const Mail = Application('Mail');
  const konto = Mail.accounts.byName(kontoName);
  const eingang = findePostfach(konto, 'INBOX');
  if (!eingang) throw new Error(`Kein Posteingang im Konto ${kontoName}.`);

  // Ziel -> Liste von IDs
  const nachZiel = {};
  for (const [id, ziel] of Object.entries(plan)) {
    (nachZiel[ziel] = nachZiel[ziel] || []).push(Number(id));
  }

  console.log(scharf ? '=== ES WIRD VERSCHOBEN ===' : '=== TROCKENLAUF (--apply zum Ausführen) ===');
  const vorhanden = new Set(eingang.messages.id());
  let gesamt = 0, fehler = 0, fehlt = 0;

  for (const [ziel, ids] of Object.entries(nachZiel)) {
    const postfach = findePostfach(konto, ziel);
    if (!postfach) {
      console.log(`  ${ziel}: Postfach fehlt, ${ids.length} Mails übersprungen. In Mail anlegen.`);
      continue;
    }
    const da = ids.filter(id => vorhanden.has(id));
    fehlt += ids.length - da.length;
    console.log(`  → ${ziel}: ${da.length} Mails`);
    if (!scharf) continue;

    let ok = 0;
    for (const id of da) {
      try {
        Mail.move(eingang.messages.byId(id), { to: postfach });
        ok += 1;
      } catch (e) {
        fehler += 1;
      }
    }
    gesamt += ok;
    console.log(`    ${ok} verschoben`);
  }

  if (fehlt) console.log(`  ${fehlt} Mails aus dem Plan liegen nicht mehr im Eingang (schon verschoben?).`);
  if (fehler) console.log(`  ${fehler} Mails konnten nicht verschoben werden.`);
  console.log(scharf ? `Fertig. ${gesamt} Nachrichten verschoben.` : 'Nichts verändert.');
}
