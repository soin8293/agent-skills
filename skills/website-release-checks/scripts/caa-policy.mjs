// RFC 8659 section 3: follow aliases within CAA(X), but climb Parent(X), not
// the alias target's parent, when that lookup produces an empty CAA RRset.
export async function relevantCaa(name, lookup) {
  const original = name.toLowerCase().replace(/\.$/, '');
  if (!/^(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$/.test(original)) throw new Error('Expected a public DNS name');
  const trace = [];
  let domain = original;
  while (domain) {
    const seen = new Set();
    let current = domain;
    while (current) {
      if (current.length > 253 || !/^(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$/.test(current)) throw new Error('Invalid CAA query target');
      if (trace.length >= 64) throw new Error('CAA total lookup budget exceeded');
      if (seen.has(current) || seen.size >= 16) throw new Error('CAA alias loop or excessive chain');
      seen.add(current);
      const response = await lookup(current);
      if (![0, 3].includes(response.Status)) throw new Error(`CAA DNS lookup failed with status ${response.Status}`);
      const answers = response.Answer || [];
      const records = answers.filter(record => record.type === 257);
      const aliases = answers.filter(record => record.type === 5);
      trace.push({ query: current, treeLevel: domain, status: response.Status, aliases, records });
      if (records.length) return { name: original, records, treeLevel: domain, trace };
      const alias = aliases.find(record => record.name.toLowerCase().replace(/\.$/, '') === current);
      current = alias ? alias.data.toLowerCase().replace(/\.$/, '') : null;
    }
    domain = domain.includes('.') ? domain.slice(domain.indexOf('.') + 1) : '';
  }
  return { name: original, records: [], treeLevel: null, trace };
}
