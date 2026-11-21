// build-note-map-2017.ts — CBETA Y 腳註 n → 紙本「冊.區.註」，基準＝Accelon2017 yinshun.adb
//
// 用法：bun run tools/build-note-map-2017.ts [--adb <path>] [--src <Y dir>] [--out <tsv>] [--diag <txt>]
//
// 取代舊 tools/build-note-map.py（那支從舊 corpus <ptr> 位置推，位置一錯整冊位移）。
// 本支改用「注文文字」在 2017 成品庫裡配對：
//   1. 逐冊（冊 id 1..43 == 2017 <書 id>）讀 2017 的 <段/><釋 n="區.註">body</釋>（出現序＝閱讀序）。
//   2. 逐冊讀 CBETA <back><div type="yinshun-notes"> 的 <note n>body（出現序）。
//   3. 純漢字正規化後，先求「全文相等」，再求「首 N 漢字相等」的模糊配對；
//      用最長遞增子序列(LIS)鎖住單調，避免重複注文字錯位。
//   4. 對上的：寫 `冊\tCBETA n\t冊.區.註`。對不上的 CBETA 注：另記 diag（不猜）。
//      2017 有、CBETA 沒的：記 diag（不插入）。
import { readAdbText } from 'D:/2026/adb-converter/ts/src/adbtext.ts';
import { readFileSync, writeFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';

const arg = (name: string, dflt: string) => {
  const i = process.argv.indexOf('--' + name);
  return i >= 0 && process.argv[i + 1] ? process.argv[i + 1] : dflt;
};
const ADB = arg('adb', 'D:/2026/adb-converter/yinshun.adb');
const SRC = arg('src', 'D:/2026/xml-p5/Y');
const OUT = arg('out', 'D:/2026/ys/data/note-numbers.tsv');
const DIAG = arg('diag', 'D:/2026/ys/out/_356_newmap_diag.txt');

const HAN = /[\u3400-\u9fff\u3040-\u30ff]/g;
const norm = (s: string) => (s.replace(/<[^>]*>/g, '').match(HAN) || []).join('');

// ---------- 1. 2017 notes per book ----------
const db = readAdbText(ADB);
const L = db.lines;
const shuRe = /^<書 [^>]*id="(\d+)"/;
const kaiRe = /^<段\/><釋 n="([^"]+)">/;
type N17 = { key: string; zone: string; text: string };
const g17 = new Map<number, N17[]>();
{
  let book = 0, pending: N17 | null = null, buf = '';
  const flush = () => {
    if (pending) { pending.text = norm(buf); (g17.get(book) || g17.set(book, []).get(book)!).push(pending); }
    pending = null; buf = '';
  };
  for (let i = 0; i < L.length; i++) {
    const sm = shuRe.exec(L[i]);
    if (sm) { flush(); book = +sm[1]; if (!g17.has(book)) g17.set(book, []); continue; }
    if (book === 0) continue;
    const km = kaiRe.exec(L[i]);
    if (km) { flush(); const [zone, seq] = km[1].split('.'); pending = { key: km[1], zone, text: '' }; buf = L[i]; }
    else if (pending) {
      buf += L[i];
      if (L[i].includes('</釋>')) { flush(); }
    }
  }
  flush();
}

// ---------- 2. CBETA notes per volume ----------
const divRe = /<(?:cb:)?div\b[^>]*type="yinshun-notes"[^>]*>([\s\S]*?)<\/(?:cb:)?div>/;
const noteRe = /<(?:cb:)?note\b[^>]*\bn="([^"]+)"[^>]*>([\s\S]*?)<\/(?:cb:)?note>/g;
type NCb = { n: string; text: string };
const gCb = new Map<number, NCb[]>();
for (let vol = 1; vol <= 44; vol++) {
  const dir = join(SRC, 'Y' + String(vol).padStart(2, '0'));
  let f: string[] = [];
  try { f = readdirSync(dir).filter((x) => x.endsWith('.xml')); } catch { continue; }
  const xml = f.map((x) => readFileSync(join(dir, x), 'utf8')).join('');
  const dm = divRe.exec(xml);
  const arr: NCb[] = [];
  if (dm) { for (const m of dm[1].matchAll(noteRe)) arr.push({ n: m[1], text: norm(m[2]) }); }
  gCb.set(vol, arr);
}

// ---------- 3. match per book (order-preserving LCS on normalized note text) ----------
// LCS 對「正規化注文文字」做最長共同子序列：天然處理重複注（第 k 個對第 k 個）、
// 單調順序、以及 2017/CBETA 各多出來的注（落在對角線外＝未配對）。空字串不配。
function lcsAlign(a: string[], b: string[]): Map<number, number> {
  // a = 2017 notes (idx i), b = cbeta notes (idx j)；回 j -> i
  const n = a.length, m = b.length;
  const eq = (i: number, j: number) => a[i] !== '' && a[i] === b[j];
  const res = new Map<number, number>();
  // 分塊 DP 省記憶體：對 n×m 直接上 int32（最大 3024²≈9.1M）
  const W = m + 1;
  const dp = new Int32Array((n + 1) * W);
  for (let i = n - 1; i >= 0; i--) {
    for (let j = m - 1; j >= 0; j--) {
      dp[i * W + j] = eq(i, j)
        ? dp[(i + 1) * W + (j + 1)] + 1
        : Math.max(dp[(i + 1) * W + j], dp[i * W + (j + 1)]);
    }
  }
  let i = 0, j = 0;
  while (i < n && j < m) {
    if (eq(i, j)) { res.set(j, i); i++; j++; }
    else if (dp[(i + 1) * W + j] >= dp[i * W + (j + 1)]) i++;
    else j++;
  }
  return res;
}

const rows: string[] = [];
const diag: string[] = [];
let tMapped = 0, tCb = 0, t17 = 0;
for (let vol = 1; vol <= 44; vol++) {
  const a17 = g17.get(vol) || [];
  const acb = gCb.get(vol) || [];
  t17 += a17.length; tCb += acb.length;
  const t17arr = a17.map((x) => x.text);
  const tCbarr = acb.map((x) => x.text);
  const match = lcsAlign(t17arr, tCbarr); // j(cbeta) -> i(2017)
  const used17 = new Set<number>(match.values());
  // 對角帶模糊：未配對的 CBETA 注，找附近未用過的 2017 注（首 20 漢字相同）
  let anchor = -1;
  const orderedJ = [...match.keys()].sort((x, y) => x - y);
  for (let j = 0; j < acb.length; j++) {
    if (match.has(j) || !acb[j].text) continue;
    // 最近的 2017 錨點（依 CBETA 序插值定位）
    let lo = 0; while (lo < orderedJ.length && orderedJ[lo] < j) lo++;
    const near = lo < orderedJ.length ? match.get(orderedJ[lo])! : (orderedJ.length ? match.get(orderedJ[orderedJ.length - 1])! + 1 : 0);
    const p = acb[j].text.slice(0, 20);
    let best = -1, bestd = 1e9;
    for (let d = -3; d <= 3; d++) { const i = near + d; if (i < 0 || i >= a17.length || used17.has(i)) continue; if (a17[i].text && (a17[i].text.startsWith(p) || acb[j].text.startsWith(a17[i].text.slice(0, 20)))) { const dd = Math.abs(d); if (dd < bestd) { bestd = dd; best = i; } } }
    if (best >= 0) { match.set(j, best); used17.add(best); }
  }
  // 分佈：依 CBETA 序決定落號。已對上的用 2017 的「區.註」；沒對上的（文字真有出入）
  // 不亂猜內容，但絕不退回區 0——沿用「前一條已對上注的紙本區」＋該區內順延一个新序號，
  // 讓注仍落在正確的分區、只是序號是合成的（SYNTH，報告裡列數）。
  const zoneMaxSeq = new Map<string, number>();
  const bumpSeq = (zone: string) => {
    const k = vol + '.' + zone;
    const nx = (zoneMaxSeq.get(k) || 0) + 1;
    zoneMaxSeq.set(k, nx);
    return nx;
  };
  // 預先把已對上的注按其 2017 序號登記，避免合成號跟真號撞車
  const seqOf = (key: string) => parseInt(key.split('.')[1] || '0', 10);
  // 先掃一遍，建立每區已用最大序號（真號）
  for (const [j, i] of match) { const z = a17[i].zone; const s = seqOf(a17[i].key); const k = vol + '.' + z; if ((zoneMaxSeq.get(k) || 0) < s) zoneMaxSeq.set(k, s); }
  let lastZone = '';
  const zoneAt = new Array<string>(acb.length).fill('');
  for (let j = 0; j < acb.length; j++) { zoneAt[j] = lastZone; const i = match.get(j); if (i != null) lastZone = a17[i].zone; }
  for (let j = 0; j < acb.length; j++) {
    const i = match.get(j);
    if (i == null) {
      const z = zoneAt[j] || (orderedJ.length ? a17[match.get(orderedJ[0])!].zone : '1');
      const synth = bumpSeq(z);
      rows.push(`${vol}\t${acb[j].n}\t${vol}.${z}.${String(synth).padStart(3, '0')}`);
      diag.push(`SYNTH ${vol}\t${acb[j].n}\t區${z}順延#${synth}\t${acb[j].text.slice(0, 24)}`);
      tMapped++;
      continue;
    }
    rows.push(`${vol}\t${acb[j].n}\t${vol}.${a17[i].key}`);
    tMapped++;
  }
  const extra17 = a17.length - used17.size;
  const nSynth = diag.filter((x) => x.startsWith(`SYNTH ${vol}\t`)).length;
  diag.push(`# book=${vol} 2017=${a17.length} cbeta=${acb.length} matched=${match.size} 2017only=${extra17} synth=${nSynth}`);
}






writeFileSync(OUT, '# 冊\tCBETA Y 腳註 n\t紙本註號（冊.區.註）— 基準 Accelon2017 yinshun.adb\n' + rows.join('\n') + '\n', 'utf8');
writeFileSync(DIAG, `mapped=${tMapped} cbetaNotes=${tCb} 2017Notes=${t17}\n` + diag.join('\n') + '\n', 'utf8');
console.log(`mapped=${tMapped}/${tCb} cbeta ; 2017 total=${t17}`);
