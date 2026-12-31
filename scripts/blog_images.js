// Generates blog/img/<slug>.jpg (cover, 1200x630) and blog/img/<slug>-fig.jpg (figure, 1200x900).
// Needs Playwright:  node scripts/blog_images.js     (the generated images are committed, so this is only for new/changed posts)
const { chromium } = require('playwright');
const { execFileSync } = require('child_process');
const path = require('path');
const fs = require('fs');
const root = path.resolve(__dirname, '..');
const meta = JSON.parse(execFileSync('python3', [path.join(root, 'scripts/build_blog.py'), '--dump-meta']).toString());
const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;');
const css = `*{margin:0;box-sizing:border-box}body{font-family:Inter,sans-serif;color:#fff;overflow:hidden}`;

const cover = m => { const [a, b] = m.accent.split(',').map(x => '#' + x); return `<!doctype html><meta charset=utf-8><style>${css}
body{width:1200px;height:630px;position:relative;background:radial-gradient(700px 500px at 85% 25%,${a}aa,transparent 65%),radial-gradient(600px 500px at 10% 100%,${b}77,transparent 65%),linear-gradient(135deg,#0a0e24,#141b40 60%,#0b1c2e)}
.grid{position:absolute;inset:0;background-image:linear-gradient(rgba(255,255,255,.04) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.04) 1px,transparent 1px);background-size:48px 48px}
.pill{position:absolute;left:70px;top:64px;padding:10px 22px;border-radius:99px;background:rgba(255,255,255,.12);border:1px solid rgba(255,255,255,.25);font-weight:700;font-size:22px;letter-spacing:.04em;text-transform:uppercase}
h1{position:absolute;left:70px;top:150px;width:700px;font-size:56px;line-height:1.1;font-weight:800;letter-spacing:-1.6px}
.em{position:absolute;right:90px;top:150px;width:300px;height:300px;border-radius:70px;background:linear-gradient(135deg,${a},${b});display:grid;place-items:center;font-size:150px;box-shadow:0 40px 80px -20px ${a}99;transform:rotate(6deg)}
.em2{position:absolute;right:300px;top:420px;width:120px;height:120px;border-radius:34px;background:rgba(255,255,255,.1);border:1px solid rgba(255,255,255,.25);transform:rotate(-10deg)}
.br{position:absolute;left:70px;bottom:52px;display:flex;align-items:center;gap:14px;font-weight:800;font-size:28px}
.br i{width:48px;height:48px;border-radius:13px;background:linear-gradient(135deg,#6d5efc,#12c6c6);display:grid;place-items:center;font-style:normal;font-size:30px}
.br span{color:#35e0d4}
</style><div class=grid></div><div class=pill>${esc(m.category)}</div><h1>${esc(m.title.replace(/:.*$/, m.title.length > 60 ? '' : '$&'))}</h1><div class=em2></div><div class=em>${m.emoji}</div><div class=br><i>R</i>Rozgaar<span>Khabar</span></div>`; };

const fig = m => { const [a, b] = m.accent.split(',').map(x => '#' + x); return `<!doctype html><meta charset=utf-8><style>${css}
body{width:1200px;height:900px;padding:60px 70px;background:linear-gradient(160deg,#0b1030,#141b40 60%,#0b1c2e);position:relative}
body:before{content:"";position:absolute;right:-120px;top:-120px;width:480px;height:480px;border-radius:50%;background:${a}55;filter:blur(60px)}
h2{position:relative;font-size:50px;line-height:1.1;font-weight:800;letter-spacing:-1.5px;margin-bottom:12px}
.s{position:relative;color:#aab3e0;font-size:24px;margin-bottom:44px}
.g{position:relative;display:grid;grid-template-columns:1fr 1fr;gap:22px}
.c{display:flex;align-items:center;gap:22px;padding:26px 28px;border-radius:26px;background:rgba(255,255,255,.07);border:1px solid rgba(255,255,255,.16);min-height:150px}
.n{flex:none;width:64px;height:64px;border-radius:20px;background:linear-gradient(135deg,${a},${b});display:grid;place-items:center;font-weight:800;font-size:32px}
.t{font-size:29px;font-weight:700;line-height:1.25}
.f{position:absolute;left:70px;right:70px;bottom:46px;display:flex;justify-content:space-between;font-weight:700;font-size:24px;color:#8f98c8}
.f b{color:#fff}.f span{color:#35e0d4}
</style><h2>${esc(m.fig_title)}</h2><div class=s>A quick visual summary</div><div class=g>${m.fig_items.map((t, i) => `<div class=c><div class=n>${i + 1}</div><div class=t>${esc(t)}</div></div>`).join('')}</div><div class=f><b>Rozgaar<span>Khabar</span></b><span>rozgaarkhabar.in/blog</span></div>`; };

(async () => {
  const b = await chromium.launch();
  for (const m of meta) {
    if (!process.env.FORCE && fs.existsSync(path.join(root, 'blog/img', m.slug + '.jpg')) && fs.existsSync(path.join(root, 'blog/img', m.slug + '-fig.jpg'))) continue;
    for (const [html, w, h, f] of [[cover(m), 1200, 630, m.slug + '.jpg'], [fig(m), 1200, 900, m.slug + '-fig.jpg']]) {
      const pg = await b.newPage({ viewport: { width: w, height: h } });
      await pg.setContent(html); await pg.waitForTimeout(400);
      await pg.screenshot({ path: path.join(root, 'blog/img', f), type: 'jpeg', quality: 84 }); await pg.close();
    }
    console.log('made', m.slug);
  }
  await b.close();
})();
