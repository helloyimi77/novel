"use strict";
(async () => {
  const status = document.getElementById("official-status");
  const list = document.getElementById("official-works");
  // Workflow commits do not trigger the legacy branch-based GitHub Pages build.
  // Load the current snapshot directly from the public main branch.
  const source = location.hostname === "helloyimi77.github.io"
    ? "https://raw.githubusercontent.com/helloyimi77/novel/main/official-stats.json"
    : "official-stats.json";
  const label = {daily: "日間", weekly: "週間", monthly: "月間"};
  try {
    const response = await fetch(source, {cache: "no-store"});
    if (!response.ok) throw new Error("Snapshot unavailable");
    const data = await response.json();
    const updated = Date.parse(data.updated_at);
    if (!Number.isFinite(updated) || !data.works?.length) throw new Error("Invalid snapshot");
    if (Date.now() - updated > 48 * 3600 * 1000) {
      status.textContent = "自動更新は停止中です。保存した統計は取得から48時間以上経過しています。";
      return;
    }
    status.textContent = "取得 " + new Intl.DateTimeFormat("ja-JP", {
      dateStyle: "short", timeStyle: "short", timeZone: "Asia/Tokyo",
    }).format(updated) + " JST（自動更新停止中）／ 週間ユニークは公式APIの値で、PVとは別です。";
    const dates = document.createElement("p");
    dates.textContent = "ランキング集計日：" + Object.keys(label)
      .map(key => label[key] + " " + data.ranking_dates[key]).join(" ／ ");
    list.before(dates);
    for (const item of data.works) {
      if (!/^n[0-9]+[a-z]+$/.test(item.ncode)) continue;
      const row = document.createElement("li");
      const link = document.createElement("a");
      link.href = "https://kasasagi.hinaproject.com/access/top/ncode/" + item.ncode + "/";
      link.textContent = item.title;
      const fmt = key => item[key].toLocaleString("ja-JP");
      row.append(link, "｜週間ユニーク " + fmt("weekly_unique") +
        " ／ 総合 " + fmt("global_point") + "pt ／ 週間 " + fmt("weekly_point") +
        "pt ／ ブクマ " + fmt("fav_novel_cnt") + " ／ " +
        Object.keys(label).map(key => label[key] + " " +
          (item.ranks[key] === null ? "上位300位外" : item.ranks[key] + "位")).join("・"));
      list.append(row);
    }
  } catch {
    status.textContent = "なろう公式統計を読み込めませんでした。既存のPV履歴には影響しません。";
  }
})();
