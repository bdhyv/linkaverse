/** Expand the resolver wire format to the original packed runtime shape. */
function entries(object, fn) {
  return Object.fromEntries(Object.entries(object).map(([key, value]) => [key, fn(value, key)]));
}

function decodeRule(row) {
  if (row.length === 3) {
    const [s, t, k] = row;
    return { s, t, k };
  }
  const [book, chapter, vs, ve, co, vo, k, targetBook = book] = row;
  const range = (b, c, first, last) => `${b} ${c}:${first}${last === first ? "" : "-" + last}`;
  return { s: range(book, chapter, vs, ve), t: range(targetBook, chapter + co, vs + vo, ve + vo), k };
}

export function decodeBundle(bundle) {
  if (!bundle.bundleVersion || bundle.bundleVersion === "1.0.0") return bundle;
  if (bundle.bundleVersion !== "2.0.0") throw new Error("Unsupported Linkaverse bundle version");
  const tables = bundle.tables;
  function lookup(pool, index) {
    if (!Number.isInteger(index) || index < 0 || index >= (pool?.length ?? 0)) {
      throw new Error("Invalid Linkaverse compact table index");
    }
    return pool[index];
  }

  const rules = (tables.rules ?? []).map(decodeRule);
  const ruleList = ids => ids.map(id => lookup(rules, id));
  const decodeUnmapped = entry =>
    Array.isArray(entry) ? { r: entry[0], s: entry[1] } : { r: entry };
  const overrides = (tables.overrides ?? []).map(pairs => {
    const chapters = {};
    let chapter = 0;
    for (let i = 0; i < pairs.length; i += 2) {
      chapter += pairs[i];
      chapters[chapter] = pairs[i + 1];
    }
    return chapters;
  });
  const mvo = (tables.mvo ?? []).map(books => entries(books, i => lookup(overrides, i)));
  const br = (tables.br ?? []).map(ids => ids.map(i => lookup(tables.bridgeRefs, i)));
  const mo = (tables.mo ?? []).map(ruleList);
  const um = (tables.um ?? []).map(rows => rows.map(decodeUnmapped));
  const schemes = entries(bundle.schemes, (raw, id) => {
    const scheme = {
      ...raw, id, maxVerses: entries(raw.maxVerses, i => lookup(tables.chapters, i)),
      mappings: ruleList(raw.mappings),
    };
    if (raw.um) scheme.um = raw.um.map(decodeUnmapped);
    return scheme;
  });
  const profiles = entries(bundle.profiles, (raw, id) => {
    const profile = { id, abbr: raw.abbr, lang: raw.lang, base: raw.base, canon: lookup(tables.canons, raw.canon) };
    const yvp = /^yvp-(\d+)-/.exec(id);
    if (raw.ext) profile.ext = raw.ext;
    else if (raw.ext === undefined && yvp) profile.ext = { youversion: Number(yvp[1]) };
    for (const [field, pool] of Object.entries({ mvo, br, mo, om: tables.om, um })) {
      if (raw[field] !== undefined) profile[field] = lookup(pool, raw[field]);
    }
    return profile;
  });
  return { bundleVersion: "1.0.0", profiles, schemes };
}
