/**
 * stamp-u.ts — build 期「doc 边界」盖章（u="文" 命名空间，退役 rag）
 *   读源頭 ys-linked.txt（含作者手工的 u="文"）。
 *   契约：
 *     · doc 边界 = 既有 u="文" 全部保留（作者/手工，不动）
 *     · 相鄰 u="文" 之间正文过长(> SPLIT 字)时，在内部 `<段>` 处补一个边界：注 `u="文" a="1"`
 *       （a="1" = auto，渲染层 2026-10-31 既有语义：非原书手工）
 *     · 不合并、不另立 rag 序号
 *   产出：
 *     <out>.txt        盖章后全文（只新增属性，原标签/属性不动）
 *     units.json       [{line,book,path,chars,h,auto}]  ← 干净正文，RAG/encode/vecs 依 h 内容寻址
 *     ledger.tsv       line<TAB>auto<TAB>h<TAB>beforeCtx<TAB>afterCtx   ← 重建时按前后文锚点对账
 *   自洽检查：units 一律从「标注档」按 u="文" 线性重导（两 u="文" 之间＝一 doc）。
 */
import { readFileSync, writeFileSync } from 'node:fs';
import { createHash } from 'node:crypto';

const SRC = process.argv[2] ?? 'D:/2026/adb-converter/build/ys-linked.txt';
const OUT = process.argv[3] ?? 'D:/2026/adb-converter/build/ys-u.txt';
const UNITS = process.argv[4] ?? 'D:/2026/adb-converter/out/ys-u-units.json';
const LEDGER = process.argv[5] ?? 'D:/2026/adb-converter/out/ys-u-ledger.tsv';
const SPLIT = 3500, HARD = 4500;

const DROP = ['聯', '註', '釋', '頁', '頁元', '嵌圖', '圖', '表', '檔', '樹', '隱', '集', '摘要頭', '英文名', '參考資料'];
const dropRe = new RegExp('<(' + DROP.join('|') + ')(?=[\\s>/])(?:(?!</\\1>).)*?</\\1>|<(?:' + DROP.join('|') + ')[^>]*/>', 'gs');
const ragText = (html: string): string => html
  .replace(dropRe, '')
  .replace(/<[^>]*>/g, '')
  .replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&apos;/g, "'").replace(/&amp;/g, '&')
  .replace(/\s+/g, ' ').trim();
const sha1 = (s: string) => createHash('sha1').update(s, 'utf8').digest('hex');

const STRUCT = ['部', '章', '節', '項', '干', '一', '數', 'Ａ', 'Ｂ', 'Ｃ', 'Ｄ', 'Ｅ', 'Ｆ', 'Ｇ', 'Ｈ', 'Ｉ', 'Ｊ', 'Ｋ', '年', '書'];
const LEVELS = ['部', '章', '節', '項', '干', '一', '數', 'Ａ', 'Ｂ', 'Ｃ', 'Ｄ', 'Ｅ', 'Ｆ', 'Ｇ', 'Ｈ', 'Ｉ', 'Ｊ', 'Ｋ'];
const openRe = new RegExp('^\\s*<((' + STRUCT.join('|') + ')(\\s[^>]*)?)>');
const clean = (s: string) => s.replace(/<[^>]*>/g, '');
const han = (s: string) => (clean(s).match(/[㐀-鿿豈-﫿]/g) ?? []).length;
const hasUWen = (line: string) => /\bu="文"/.test(/^<[^>]*>/.exec(line)?.[0] ?? '');
const isDuanNoU = (line: string) => /^<段(?![^>]*\bu=")/.test(line) && /^<段/.test(line);

/** 在開標籤注入 ` u="文" a="1"`；自閉合 `<段/>` 要插在 `/` 之前，若已帶 u 則跳過 */
function injectUWen(line: string): string {
  const m = /^<([^\s>/]+)((?:[^>]*?))(\/?)>/.exec(line);   // 名不吞 `/`，slash 末段單獨捕
  if (!m) return line;
  if (/\bu="/.test(m[2])) return line;                     // 已有 u，不重複注
  const rebuilt = `<${m[1]}${m[2]} u="文" a="1"${m[3]}>`;
  return rebuilt + line.slice(m[0].length);
}

const lines = readFileSync(SRC, 'utf8').split('\n');
const stamped = lines.slice();

type Unit = { line: number; book: string; path: string[]; text: string; chars: number; auto: boolean };
const units: Unit[] = [];
let cur: Unit | null = null;
let curBook = '(none)', curPath: string[] = [];
const flush = () => { if (cur && cur.chars > 0) units.push(cur); cur = null; };
const open = (line: number, auto: boolean) => { flush(); cur = { line, book: curBook, path: curPath.slice(), text: '', chars: 0, auto }; };

for (let i = 0; i < lines.length; i++) {
  const ln = lines[i];
  const om = openRe.exec(ln);
  if (om) {
    const tag = om[2];
    if (tag === '書') { curBook = clean(ln).trim().slice(0, 28) || `書@${i}`; curPath = []; open(i, false); }
    else if (hasUWen(ln)) {
      const lv = LEVELS.indexOf(tag);
      if (lv >= 0) curPath = curPath.slice(0, lv).concat(clean(ln).trim());
      open(i, false);                                  // 作者手工 u="文" → 保留，边界
    } else {
      // 有結構標籤但沒 u="文"：不是邊界，正文併入當前单元（標題文字也計入）
    }
  } else if (isDuanNoU(ln) && cur && cur.chars >= SPLIT) {
    // 超长区间遇到 <段>：补一个 auto 边界
    stamped[i] = injectUWen(ln);
    open(i, true);
  }
  if (cur) { const t = ragText(ln); if (t) { cur.text += (cur.text ? ' ' : '') + t; cur.chars += han(ln); } }
}
flush();

writeFileSync(OUT, stamped.join('\n'), 'utf8');

// 自洽：units 从「标注档」按 u="文" 线性重导（两 u="文" 之间＝一 doc），确保 RAG 只认 u="文"。
// 「連續目錄節點」規則（作者 2026-12-03）：一連串「有標題、無內文」的手工 u="文"（如 章→節→項
// 的 正釋／懸論／乙 相…），只在**最上層那個**切一個 doc，其餘併進去（錨點仍留在正文供導覽，
// 只是不各自成一個微 doc）。auto(`a="1"`) 邊界落在長正文中段、必然已進內文 → 照常切。
const uRe = /^\s*<[^>]*\bu="文"/;
const lin: Unit[] = [];
let c: Unit | null = null; let b0 = curBook; let hasBody = false;
for (let i = 0; i < stamped.length; i++) {
  const m = /^\s*<書[^>]*>/.exec(stamped[i]);
  if (m) b0 = clean(stamped[i]).trim().slice(0, 28);
  if (uRe.test(stamped[i])) {
    const isAuto = /\ba="1"/.test(stamped[i]);
    const newBook = !!c && c.book !== b0;
    if (c && !hasBody && !newBook && !isAuto) {
      // 連續目錄節點 → 不切，把標題文字併入最上層那個 doc（保留 c.line＝最上層錨點）
      const t = ragText(stamped[i]); if (t) { c.text += ' ' + t; c.chars += han(stamped[i]); }
    } else {
      if (c && c.chars > 0) lin.push(c);
      c = { line: i, book: b0, path: [], text: ragText(stamped[i]), chars: han(stamped[i]), auto: isAuto };
      hasBody = false;
    }
  } else if (c) { const t = ragText(stamped[i]); if (t) { c.text += ' ' + t; c.chars += han(stamped[i]); hasBody = true; } }
}
if (c && c.chars > 0) lin.push(c);

const finalU = lin.map((u) => ({ line: u.line, auto: u.auto, book: u.book, chars: u.chars, h: sha1(u.text), text: u.text }));
writeFileSync(UNITS, JSON.stringify(finalU, null, 1), 'utf8');
// ledger
const ctxOf = (i: number) => { let k = i - 1; while (k >= 0 && !ragText(lines[k])) k--; const before = ragText(lines[k] ?? '').slice(-24); let j = i + 1; while (j < lines.length && !ragText(lines[j])) j++; const after = ragText(lines[j] ?? '').slice(0, 24); return [before, after]; };
const led: string[] = ['line\tauto\th\tbefore_ctx\tafter_ctx'];
for (const u of finalU) { const [b, a] = ctxOf(u.line); led.push(`${u.line}\t${u.auto ? 1 : 0}\t${u.h}\t${b}\t${a}`); }
writeFileSync(LEDGER, led.join('\n') + '\n', 'utf8');

const a = finalU.map((u) => u.chars).sort((x, y) => x - y);
const p = (q: number) => a[Math.floor(a.length * q)] ?? 0;
const autoN = finalU.filter((u) => u.auto).length;
const curU = finalU.filter((u) => !u.auto).length;
console.log(`units=${finalU.length}  手工u=${curU}  auto(u a=1)=${autoN}   字 p10=${p(.1)} p50=${p(.5)} p90=${p(.9)} p99=${p(.99)} max=${a.at(-1)}  >4500=${a.filter((x) => x > 4500).length}`);
console.log(`自洽: 線性重導 units=${finalU.length}`);
const tagleak = finalU.filter((u) => /[<>]/.test(u.text)).length;
console.log(`乾淨檢查: 含 < > 殘留=${tagleak}`);
console.log(`寫入 ${OUT} | ${UNITS} | ${LEDGER}`);
