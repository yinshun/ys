// extract-note-lines-2017.ts — 從 2017 yinshun.adb 抽每冊每條 <釋> 的**原書分行**，
// 給 notes-to-page.py 當「注文依原本長度斷行」的依據（裕文 608：注文的長度依原本的長度斷行）。
// 輸出 build/note-lines-2017.json：{ 冊: { "區.註": [行1, 行2, …] } }
import { readAdbText } from 'D:/2026/adb-converter/ts/src/adbtext.ts';
import { writeFileSync } from 'node:fs';

const db = readAdbText('D:/2026/adb-converter/yinshun.adb');
const L: string[] = db.lines as any;

const shuRe = /^<書 [^>]*id="(\d+)"/;
const kaiRe = /^<段\/><釋 n="([^"]+)">/;
const out: Record<string, Record<string, string[]>> = {};
let book = '';
let cur: { key: string; lines: string[] } | null = null;

const flush = () => {
  if (!cur || !book) return;
  (out[book] ||= {})[cur.key] = cur.lines;
  cur = null;
};

for (const raw of L) {
  const sm = shuRe.exec(raw);
  if (sm) { flush(); book = sm[1]; continue; }
  const km = kaiRe.exec(raw);
  if (km) {
    flush();
    cur = { key: km[1], lines: [raw.slice(km[0].length)] };
    continue;
  }
  if (cur) {
    const end = raw.indexOf('</釋>');
    if (end >= 0) {
      cur.lines.push(raw.slice(0, end));
      flush();
    } else {
      cur.lines.push(raw);
    }
  }
}
flush();

let books = 0, notes = 0, multiline = 0;
for (const b of Object.keys(out)) {
  books++;
  for (const k of Object.keys(out[b])) {
    notes++;
    if (out[b][k].length > 1) multiline++;
  }
}
writeFileSync('D:/2026/ys/build/note-lines-2017.json', JSON.stringify(out), 'utf8');
console.log(`2017 注文分行抽取：${books} 冊、${notes} 條、跨行 ${multiline} 條`);
