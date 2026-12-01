// Test du filtre Hall of Fame : une fiche sans validation de l'équipe ne s'affiche jamais.
// Lancer : node --test _src/hall-of-fame.test.mjs
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fichesPubliables } from '../hall-of-fame.js';

const AUJ = '2026-12-01';
const base = { id: 'x', prenom: 'Exemple', metier: 'Montage vidéo', resultat: '+1 000 €', texte: 'Texte.' };
const avec = (v) => ({ fiches: [{ ...base, valide_par_equipe_le: v }] });

test('une fiche validée à une date passée s’affiche', () => {
  assert.equal(fichesPubliables(avec('2026-11-28'), AUJ).length, 1);
});

test('validée aujourd’hui : s’affiche', () => {
  assert.equal(fichesPubliables(avec(AUJ), AUJ).length, 1);
});

for (const v of [undefined, null, '', '   ', true, 'oui', 'validé', '28/11/2026', '2026-13-01', '2026-02-30', '2027-01-01', 20261128]) {
  test(`validation ${JSON.stringify(v)} : la fiche ne s’affiche pas`, () => {
    assert.equal(fichesPubliables(avec(v), AUJ).length, 0);
  });
}

test('fichier absent, vide ou mal formé : rien ne s’affiche', () => {
  for (const d of [undefined, null, {}, [], 'texte', { fiches: 'x' }, { fiches: [null, 3] }]) {
    assert.deepEqual(fichesPubliables(d, AUJ), []);
  }
});

test('fiche validée mais sans résultat : ne s’affiche pas', () => {
  assert.equal(fichesPubliables({ fiches: [{ ...base, resultat: '', valide_par_equipe_le: '2026-11-28' }] }, AUJ).length, 0);
});

test('les plus récemment validées d’abord', () => {
  const d = { fiches: [
    { ...base, id: 'a', valide_par_equipe_le: '2026-10-01' },
    { ...base, id: 'b', valide_par_equipe_le: '2026-11-20' },
  ] };
  assert.deepEqual(fichesPubliables(d, AUJ).map((f) => f.id), ['b', 'a']);
});

test('le vrai fichier de données : les fiches non validées sont écartées', () => {
  const d = JSON.parse(readFileSync(new URL('../data/hall-of-fame.json', import.meta.url)));
  const sans = d.fiches.filter((f) => !f.valide_par_equipe_le);
  assert.ok(sans.length >= 1, 'le fichier doit garder au moins une fiche non validée, pour la preuve');
  const ids = fichesPubliables(d, AUJ).map((f) => f.id);
  for (const f of sans) assert.ok(!ids.includes(f.id), `${f.id} ne doit pas s’afficher`);
});
