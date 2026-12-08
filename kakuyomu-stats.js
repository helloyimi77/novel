(() => {
  'use strict';
  const status = document.getElementById('kakuyomu-status');
  const fields = ['totalPv','followers','stars'];
  const isCount = n => Number.isSafeInteger(n) && n >= 0;
  const number = new Intl.NumberFormat('ja-JP');
  const timestamp = new Intl.DateTimeFormat('ja-JP', {timeZone:'Asia/Tokyo', dateStyle:'short', timeStyle:'short'});
  const append = (row, tag, text) => {
    const el = document.createElement(tag);
    el.textContent = text;
    row.append(el);
    return el;
  };
  async function render() {
    const response = await fetch('./kakuyomu-stats.json', {cache:'no-store'});
    if (!response.ok) throw Error('Fetch failed');
    const {schemaVersion,snapshots} = await response.json();
    if (schemaVersion !== 1 || !Array.isArray(snapshots) || !snapshots.length) throw Error('Invalid history');
    const latest = snapshots.at(-1), prior = snapshots.at(-2);
    if (!Array.isArray(latest.works) || latest.works.length !== 8 || new Set(latest.works.map(w=>w.id)).size !== 8) throw Error('Incomplete data');
    const previous = new Map((prior?.works || []).map(w=>[w.id,w]));
    const rows = document.createDocumentFragment();
    for (const work of latest.works) {
      if (!/^[0-9]{16,20}$/.test(work.id) || typeof work.title !== 'string' || !fields.every(k=>isCount(work[k]))) throw Error('Invalid work');
      const tr = document.createElement('tr');
      const titleCell = append(tr,'th','');
      titleCell.scope='row';
      titleCell.style.textAlign='left';
      const link = append(titleCell,'a',work.title);
      link.href = 'https://kakuyomu.jp/works/' + work.id;
      for (const key of fields) {
        const before = previous.get(work.id)?.[key], delta = work[key] - before;
        const change = isCount(before) ? ' (' + (delta > 0 ? '+' : '') + number.format(delta) + ')' : '';
        append(tr, 'td', number.format(work[key]) + change);
      }
      rows.append(tr);
    }
    status.textContent = '最終観測: ' + timestamp.format(new Date(latest.observedAt)) + ' JST' +
      (prior ? ' ／ 比較元: ' + timestamp.format(new Date(prior.observedAt)) + ' JST' : ' ／ 初回記録');
    document.getElementById('kakuyomu-rows').replaceChildren(rows);
    document.getElementById('kakuyomu-table').hidden = false;
  }
  render().catch(() => { status.textContent='カクヨムの記録を読み込めませんでした。'; });
})();
