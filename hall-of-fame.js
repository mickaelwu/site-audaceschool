// Hall of Fame : seules les fiches validées par l'équipe s'affichent. Utilisé par hall-of-fame.html et par _src/hall-of-fame.test.mjs.

function dateValide(v, aujourdhui) {
  if (typeof v !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(v)) return false;
  const d = new Date(v + 'T00:00:00Z');
  // refuse les dates qui n'existent pas (2026-02-30) et celles du futur
  return !isNaN(d) && d.toISOString().slice(0, 10) === v && v <= aujourdhui;
}

const texte = (s) => typeof s === 'string' && s.trim() !== '';

export function fichesPubliables(data, aujourdhui = new Date().toISOString().slice(0, 10)) {
  const fiches = data && Array.isArray(data.fiches) ? data.fiches : [];
  return fiches
    .filter((f) => f && typeof f === 'object' && texte(f.prenom) && texte(f.resultat) && dateValide(f.valide_par_equipe_le, aujourdhui))
    .sort((a, b) => (a.valide_par_equipe_le < b.valide_par_equipe_le ? 1 : -1));
}
