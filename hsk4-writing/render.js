// HTML → PDF. 사용법: node render.js [미리보기 폴더]
const { chromium } = require('playwright');
const path = require('path');

const files = [
  ['student.html', 'HSK4_쓰기70번_학생용_연습지.pdf'],
  ['teacher.html', 'HSK4_쓰기70번_교사용_교안.pdf'],
];

(async () => {
  const shots = process.argv[2];
  const browser = await chromium.launch();
  for (const [html, pdf] of files) {
    const pg = await browser.newPage({ viewport: { width: 794, height: 1123 } });
    await pg.goto('file://' + path.join(__dirname, html));
    await pg.evaluate(() => document.fonts.ready);
    await pg.waitForTimeout(500);
    await pg.pdf({ path: path.join(__dirname, pdf), format: 'A4', printBackground: true, preferCSSPageSize: true });
    if (shots) {
      const pages = await pg.$$('section.page');
      for (let i = 0; i < pages.length; i++) {
        await pages[i].screenshot({ path: path.join(shots, `${html.replace('.html', '')}_${i + 1}.png`) });
      }
      const over = await pg.$$eval('section.page', (ps) =>
        ps.map((p, i) => [i + 1, p.scrollHeight - p.clientHeight]).filter((x) => x[1] > 0));
      console.log(html, 'pages', pages.length, 'overflow', JSON.stringify(over));
    }
    console.log('wrote', pdf);
  }
  await browser.close();
})();
