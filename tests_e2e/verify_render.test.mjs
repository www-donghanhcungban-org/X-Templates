import assert from 'node:assert/strict';
import { execFile } from 'node:child_process';
import { createServer } from 'node:http';
import { copyFile, mkdtemp, readdir, rm, symlink, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { promisify } from 'node:util';

const execute = promisify(execFile);
const template = fileURLToPath(new URL('../framework/templates/ui-gates/verify-render.mjs', import.meta.url));
const frameMetrics = fileURLToPath(new URL('../framework/templates/ui-gates/frame-metrics.mjs', import.meta.url));
const nodeModules = fileURLToPath(new URL('./verify-render-deps/node_modules', import.meta.url));
const SAMPLE_IMAGE = 'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7';
const STATES = ['default', 'hover', 'focus'];

function page({ css = '', narrowCSS = '', markup = '' } = {}) {
  return `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Verify-render sample</title>
<style>
  body { margin: 24px; background: #fff; color: #111; }
  button { min-width: 48px; min-height: 44px; background: #fff; color: #111; border: 2px solid currentColor; }
  button:hover, button:focus-visible { background: #111; color: #fff; }
  button:focus-visible { outline: 3px solid #00e; outline-offset: 2px; }
  @media (prefers-color-scheme: dark) {
    body { background: #111; color: #fff; }
    button:focus-visible { outline-color: #9cf; }
  }
  .narrow { display: none; }
  @media (max-width: 320px) { ${narrowCSS} }
  ${css}
</style>
</head>
<body><main><h1>Book a room</h1><button id="sample">Check rooms</button>${markup}</main></body>
</html>`;
}

async function fixture(t, html) {
  const root = await mkdtemp(join(tmpdir(), 'xt-verify-render-'));
  t.after(() => rm(root, { recursive: true, force: true }));
  const script = join(root, 'verify-render.mjs');
  const sample = 'sample #1.html';
  await copyFile(template, script);
  await copyFile(frameMetrics, join(root, 'frame-metrics.mjs'));
  await symlink(nodeModules, join(root, 'node_modules'), 'junction');
  await writeFile(join(root, sample), html);
  const target = pathToFileURL(join(root, sample)).href;
  return {
    target,
    async exceptions(entries) {
      const file = join(root, 'exceptions.json');
      await writeFile(file, JSON.stringify({ schema: 1, exceptions: entries }));
      return file;
    },
    async run(args = [], env = process.env, targets = [sample]) {
      let result;
      try {
        const { stdout, stderr } = await execute(process.execPath, [script, ...targets, ...args], { cwd: root, env });
        result = { code: 0, stdout, stderr };
      } catch (error) {
        if (typeof error.code !== 'number') throw error;
        result = { code: error.code, stdout: error.stdout, stderr: error.stderr };
      }
      // Cổng đã che userinfo/query khỏi định danh; số đo từng phạm vi vào log CI để xem lại khi job xanh.
      t.diagnostic(`verify-render exit=${result.code}\n${result.stdout.trimEnd()}`);
      return result;
    },
  };
}

async function serve(t, routes) {
  const server = createServer((request, response) => {
    const route = routes[new URL(request.url, 'http://localhost').pathname];
    response.writeHead(route ? 200 : 404, { 'content-type': 'text/html; charset=utf-8' });
    response.end(route ?? '<!doctype html><title>missing</title>');
  });
  await new Promise((done) => server.listen(0, '127.0.0.1', done));
  t.after(() => new Promise((done) => server.close(done)));
  return server.address().port;
}

const status = ({ code, stdout, stderr }, expected) => assert.equal(code, expected, stdout + stderr);

test('strict reports an axe tag selection with no rules', async (t) => {
  const sample = await fixture(t, page({ markup: `<img src="${SAMPLE_IMAGE}">` }));
  const result = await sample.run(['--strict', '--widths', '320', '--tags', 'wcag2aaaa']);
  status(result, 1);
  assert.match(result.stdout, /^UNMEASURED .*check=axe /m);
});

test('strict reports contrast that exceeds the control content measurement budget', async (t) => {
  for (const [count, reason] of [
    [47, null],
    [48, 'còn phần tử chưa xét nội dung giả'],
    [198, 'còn phần tử con ngoài giới hạn đo tương phản'],
  ]) {
    const filler = '<span></span>'.repeat(count);
    const sample = await fixture(t, page({
      css: '#complex:hover { background: #fff; color: #111; } #complex:hover .measured { color: #eee; }'
        + ' .detail::after { content: "Book a room"; }',
      markup: `<button id="complex" aria-label="Book a room"><span class="measured">Book a room</span>${filler}<span class="detail"></span></button>`,
    }));
    const result = await sample.run(['--strict', '--widths', '320']);
    status(result, 1);
    assert.match(result.stdout, /^✗ .*state=hover check=contrast element="#complex"/m);
    const unknown = result.stdout.split('\n').find((line) => line.startsWith('UNMEASURED ') && line.includes('check=contrast element="#complex"'));
    assert.equal(unknown?.split(' — ')[1] ?? null, reason, `${count} fillers: ${result.stdout}`);
  }
});

test('contrast sees text assigned directly to an open shadow slot', async (t) => {
  for (const [color, code] of [['#eee', 1], ['#111', 0]]) {
    const sample = await fixture(t, page({
      css: '#chip:hover { background: #fff; color: #111; }',
      markup: `<button id="chip"><label-chip>Book a room</label-chip></button><script>
        const shadow = document.querySelector('label-chip').attachShadow({ mode: 'open' });
        shadow.innerHTML = '<style>:host-context(button:hover) slot { color: ${color}; }</style><slot><span>Fallback</span></slot>';
      </script>`,
    }));
    const result = await sample.run(['--strict', '--widths', '320']);
    status(result, code);
    if (code) assert.match(result.stdout, /^✗ .*state=hover check=contrast element="#chip"/m);
  }
});

const scoped = (width, theme, state) => `viewport=${width}x800 theme=${theme} state=${state}`;
const count = (stdout, label, width, theme, state, expected) => {
  const line = stdout.split('\n').find((row) => row.startsWith(label + ' ') && row.includes(scoped(width, theme, state)));
  assert.ok(line, stdout);
  assert.ok(line.endsWith(expected), line);
};

function exception(target, overrides = {}) {
  return {
    target, width: 320, theme: 'light', state: 'default', check: 'contrast', element: '#sample',
    reason: 'Gradient requires a manual contrast reading', evidence: 'reviews/manual-contrast.md#sample',
    expires: '2099-12-31', ...overrides,
  };
}

test('strict axe and contrast actually run on desktop and both default narrow widths in each requested theme', async (t) => {
  const sample = await fixture(t, page());
  const result = await sample.run(['--strict', '--themes', 'light,dark']);
  status(result, 0);
  assert.doesNotMatch(result.stdout, /^UNMEASURED /m);
  assert.match(result.stdout, /sample%20%231\.html/);
  for (const width of [1280, 320, 280]) {
    for (const theme of ['light', 'dark']) {
      const axe = result.stdout.split('\n').find((line) => line.startsWith('AXE ') && line.includes(scoped(width, theme, 'default')));
      assert.match(axe ?? '', /measured=[1-9]\d* unmeasured=0 exempted=0$/);
      for (const state of STATES) count(result.stdout, 'CONTRAST', width, theme, state, 'measured=1 unmeasured=0 exempted=0');
    }
  }
});

test('axe fails for an image or mismatched visible label at the narrow viewport, even with a matching exemption', async (t) => {
  for (const [rule, element, markup] of [
    ['image-alt', '#missing-alt', `<img class="narrow" id="missing-alt" src="${SAMPLE_IMAGE}" width="32" height="32">`],
    ['label-content-name-mismatch', '#label-mismatch', '<button class="narrow" id="label-mismatch" aria-label="Cancel">Continue</button>'],
  ]) {
    const sample = await fixture(t, page({
      narrowCSS: '.narrow { display: inline-block; }',
      markup,
    }));
    const file = await sample.exceptions([
      exception(sample.target, { check: `axe:${rule}`, element }),
    ]);
    const result = await sample.run(['--strict', '--widths', '320', '--exceptions', file]);
    status(result, 1);
    const failures = result.stdout.split('\n').filter((line) => line.startsWith('✗ '));
    assert.ok(failures.some((line) => line.includes(scoped(320, 'light', 'default')) && line.includes(`check=axe:${rule} element="${element}"`)), result.stdout);
    assert.ok(!failures.some((line) => line.includes(scoped(1280, 'light', 'default'))), result.stdout);
    assert.match(result.stdout, new RegExp(`EXCEPTION UNUSED .*check=axe:${rule}`));
    assert.doesNotMatch(result.stdout, new RegExp(`^EXEMPTED .*check=axe:${rule}`, 'm'));
  }
});

test('transparent hover inherits the Chromium canvas of the root color scheme', async (t) => {
  const sample = await fixture(t, page({ css: `
    :root { color-scheme: light dark; }
    body { background: transparent; }
    h1 { background: #fff; color: #111; }
    #sample:hover { background: transparent; color: #111; }
  ` }));
  const args = ['--strict', '--widths', '320'];
  const light = await sample.run([...args, '--themes', 'light']);
  status(light, 0);
  assert.doesNotMatch(light.stdout, /^(?:UNMEASURED|✗) /m);
  const dark = await sample.run([...args, '--themes', 'dark']);
  status(dark, 1);
  const failures = dark.stdout.split('\n').filter((line) => line.startsWith('✗ '));
  assert.equal(failures.length, 2, dark.stdout);
  for (const width of [1280, 320]) {
    assert.ok(failures.some((line) => line.includes(scoped(width, 'dark', 'hover')) &&
      line.includes('check=contrast element="#sample"')), dark.stdout);
    count(dark.stdout, 'CONTRAST', width, 'dark', 'hover', 'measured=1 unmeasured=0 exempted=0');
  }
});

test('strict fails on narrow gradient until every unmeasured rule and state is exempted', async (t) => {
  const sample = await fixture(t, page({
    narrowCSS: '#sample { background-image: linear-gradient(#ddd, #fff); color: #111; }',
  }));
  const args = ['--widths', '320'];
  const strict = await sample.run(['--strict', ...args]);
  status(strict, 1);
  for (const state of STATES) {
    count(strict.stdout, 'CONTRAST', 1280, 'light', state, 'measured=1 unmeasured=0 exempted=0');
    count(strict.stdout, 'CONTRAST', 320, 'light', state, 'measured=0 unmeasured=1 exempted=0');
  }
  assert.match(strict.stdout, /^UNMEASURED .*viewport=320x800 .*nền là ảnh\/gradient/m);
  const manualAxe = strict.stdout.split('\n').filter((line) => line.startsWith('UNMEASURED ') && line.includes('check=axe:'));
  const entries = STATES.map((state) => exception(sample.target, { state }));
  // axe may request manual review as well. Assert its exact expected scope before adding the independent review.
  for (const line of manualAxe) {
    assert.ok(line.includes(scoped(320, 'light', 'default')), line);
    assert.match(line, /check=axe:color-contrast element="#sample"/);
    entries.push(exception(sample.target, { check: 'axe:color-contrast' }));
  }
  const advisory = await sample.run(args);
  status(advisory, 0);
  assert.match(advisory.stdout, /^UNMEASURED /m);
  assert.doesNotMatch(advisory.stdout, /^✓/m);

  const file = await sample.exceptions(entries);
  const allowed = await sample.run(['--strict', ...args, '--exceptions', file]);
  status(allowed, 0);
  assert.match(allowed.stdout, /^UNMEASURED /m);
  assert.match(allowed.stdout, /^EXEMPTED .*reason=".+".* evidence=".+"/m);
  assert.doesNotMatch(allowed.stdout, /^✓/m);
  for (const state of STATES) count(allowed.stdout, 'CONTRAST', 320, 'light', state, 'measured=0 unmeasured=1 exempted=1');

  await sample.exceptions([
    ...entries.filter((item) => item.state !== 'focus'),
    exception(sample.target, { state: 'focus', expires: '2000-02-29' }),
    exception(sample.target, { state: 'focus', width: 1280 }),
  ]);
  const expired = await sample.run(['--strict', ...args, '--exceptions', file]);
  status(expired, 1);
  assert.match(expired.stdout, /EXCEPTION EXPIRED .*viewport=320x800 .*state=focus/);
  assert.match(expired.stdout, /EXCEPTION UNUSED .*viewport=1280x800 .*state=focus/);
});

test('malformed or conflicting exceptions and invalid widths fail before browser launch', async (t) => {
  const sample = await fixture(t, page());
  const invalid = [
    { expires: '2099-02-29' }, { expires: '2099-02-30' }, { evidence: ' ' }, { reason: '' },
    { width: 320.5 }, { check: 'layout' }, { element: '*' },
  ];
  for (const changes of invalid) {
    const file = await sample.exceptions([exception(sample.target, changes)]);
    const result = await sample.run(['--strict', '--exceptions', file]);
    status(result, 2);
    assert.match(result.stderr, /Cấu hình không hợp lệ/);
  }
  const duplicate = await sample.exceptions([exception(sample.target), exception(sample.target, { reason: 'Other' })]);
  const conflict = await sample.run(['--strict', '--exceptions', duplicate]);
  status(conflict, 2);
  assert.match(conflict.stderr, /trùng phạm vi/);
  const width = await sample.run(['--widths', '1.5,Infinity']);
  status(width, 2);
  assert.match(width.stderr, /số nguyên dương/);
});

test('disabled controls, including those inside a disabled fieldset, are outside the contrast scope', async (t) => {
  const sample = await fixture(t, page({
    markup: '<fieldset disabled><legend>Frozen</legend><button id="frozen" tabindex="0">Frozen</button></fieldset>' +
      '<button id="off" tabindex="0" disabled>Off</button>',
  }));
  const result = await sample.run(['--strict', '--widths', '320']);
  status(result, 0);
  assert.doesNotMatch(result.stdout, /^UNMEASURED /m);
  for (const state of STATES) count(result.stdout, 'CONTRAST', 320, 'light', state, 'measured=1 unmeasured=0 exempted=0');
});

test('report identifiers hide userinfo and query values while exceptions still match the full target', async (t) => {
  const port = await serve(t, { '/page.html': page() });
  const sample = await fixture(t, page());
  const target = `http://user:pw-secret@127.0.0.1:${port}/page.html?token=query-secret#frag-secret`;
  const result = await sample.run(['--strict', '--widths', '320'], process.env, [target]);
  status(result, 0);
  assert.doesNotMatch(result.stdout + result.stderr, /pw-secret|query-secret|frag-secret|user:/);
  assert.match(result.stdout, new RegExp(`^AXE target="http://127\\.0\\.0\\.1:${port}/page\\.html\\[đã che\\]" `, 'm'));
  const file = await sample.exceptions([exception(target, { check: 'axe:image-alt', element: '#missing' })]);
  const unused = await sample.run(['--strict', '--widths', '320', '--exceptions', file], process.env, [target]);
  status(unused, 0);
  assert.match(unused.stdout, /^EXCEPTION UNUSED target="http:\/\/127\.0\.0\.1:\d+\/page\.html\[đã che\]"/m);
  assert.doesNotMatch(unused.stdout + unused.stderr, /pw-secret|query-secret|frag-secret/);
});

test('an element identifier with an escaped asterisk is exact, while a bare or backslash-pair asterisk is a wildcard', async (t) => {
  const sample = await fixture(t, page({ markup: '<button id="star*name">Star</button>' }));
  const accepted = await sample.exceptions([exception(sample.target, { element: '#star\\*name' })]);
  const exact = await sample.run(['--strict', '--widths', '320', '--exceptions', accepted]);
  status(exact, 0);
  assert.match(exact.stdout, /EXCEPTION UNUSED .*element="#star\\\\\*name"/);
  for (const element of ['#star*name', '#a\\\\*']) {
    const file = await sample.exceptions([exception(sample.target, { element })]);
    const wildcard = await sample.run(['--strict', '--widths', '320', '--exceptions', file]);
    status(wildcard, 2);
    assert.match(wildcard.stderr, /ký tự đại diện/);
  }
});

test('an HTTP error page is UNMEASURED instead of passing', async (t) => {
  const port = await serve(t, { '/ok.html': page() });
  const sample = await fixture(t, page());
  const missing = `http://127.0.0.1:${port}/missing.html?token=query-secret`;
  const result = await sample.run(['--strict', '--widths', '320'], process.env, [missing]);
  status(result, 2);
  assert.match(result.stderr, /UNMEASURED.*HTTP 404 tại "?http:\/\/127\.0\.0\.1:\d+\/missing\.html\[đã che\]/);
  assert.doesNotMatch(result.stdout + result.stderr, /query-secret|^✓/m);
  const ok = await sample.run(['--strict', '--widths', '320'], process.env, [`http://127.0.0.1:${port}/ok.html`]);
  status(ok, 0);
});

async function closedPort() {
  const server = createServer();
  await new Promise((done) => server.listen(0, '127.0.0.1', done));
  const { port } = server.address();
  await new Promise((done) => server.close(done));
  return port;
}

test('a navigation failure does not echo userinfo, query or fragment of the target', async (t) => {
  const sample = await fixture(t, page());
  const target = `http://user:pw-secret@127.0.0.1:${await closedPort()}/p.html?token=query-secret#frag-secret`;
  const result = await sample.run(['--strict', '--widths', '320'], process.env, [target]);
  status(result, 2);
  assert.match(result.stderr, /UNMEASURED.*không chạy hết cổng/);
  assert.doesNotMatch(result.stdout + result.stderr, /pw-secret|query-secret|frag-secret/);
});

test('a hover colour reached through a transition is measured at its final value', async (t) => {
  const sample = await fixture(t, page({ css: `
    #sample { transition: color 2s linear; }
    #sample:hover, #sample:focus-visible { background: #fff; color: #d0d0d0; }
  ` }));
  const result = await sample.run(['--strict', '--widths', '320']);
  status(result, 1);
  const failures = result.stdout.split('\n').filter((line) => line.startsWith('✗ '));
  for (const width of [1280, 320]) {
    for (const state of ['hover', 'focus']) {
      assert.ok(failures.some((line) => line.includes(scoped(width, 'light', state)) &&
        line.includes('check=contrast element="#sample"')), result.stdout);
    }
  }
  assert.ok(!failures.some((line) => line.includes('state=default')), result.stdout);
});

test('an infinite animation on the control is UNMEASURED instead of a guess', async (t) => {
  // Keep both ends readable so axe does not fail based on when it samples the animation.
  const sample = await fixture(t, page({ css: `
    @keyframes pulse { from { color: #111; } to { color: #333; } }
    #sample { animation: pulse 1s infinite alternate; }
  ` }));
  const strict = await sample.run(['--strict', '--widths', '320']);
  status(strict, 1);
  assert.match(strict.stdout, /^UNMEASURED .*check=contrast element="#sample" — hoạt ảnh vô hạn/m);
  for (const state of STATES) count(strict.stdout, 'CONTRAST', 320, 'light', state, 'measured=0 unmeasured=1 exempted=0');
  const advisory = await sample.run(['--widths', '320']);
  status(advisory, 0);
  assert.doesNotMatch(advisory.stdout, /^✓/m);
});

const contrastLine = (stdout, needle) => stdout.split('\n').find((line) => line.startsWith('✗ ') && line.includes('check=contrast') && line.includes(needle));

test('controls inside an iframe are measured, not skipped', async (t) => {
  const inner = '<button style="color:#ddd;background:#fff;min-width:48px;min-height:44px">Pay</button>';
  const sample = await fixture(t, page({ markup: `<iframe title="payment" width="200" height="80" srcdoc="${inner.replaceAll('"', '&quot;')}"></iframe>` }));
  const result = await sample.run(['--strict', '--widths', '320']);
  status(result, 1);
  assert.ok(contrastLine(result.stdout, 'element="frame[1] '), result.stdout);
});

test('a control inside a shadow root is measured against the host background', async (t) => {
  const sample = await fixture(t, page({
    css: 'x-card { display: block; background: #111; padding: 8px; }',
    markup: `<x-card id="card"></x-card><script>
      const root = document.getElementById('card').attachShadow({ mode: 'open' });
      root.innerHTML = '<button style="color:#222;background:transparent;min-width:48px;min-height:44px">Shadow</button>';
    </script>`,
  }));
  const result = await sample.run(['--strict', '--widths', '320']);
  status(result, 1);
  assert.ok(contrastLine(result.stdout, 'state=default'), result.stdout);
});

test('text colour of a child element and of ::before is measured, not only the control colour', async (t) => {
  const child = await fixture(t, page({ markup: '<button id="child"><span style="color:#ddd">Quiet label</span></button>' }));
  const childResult = await child.run(['--strict', '--widths', '320']);
  status(childResult, 1);
  assert.ok(contrastLine(childResult.stdout, 'element="#child"'), childResult.stdout);
  const pseudo = await fixture(t, page({ css: '#icon::before { content: "!"; color: #ddd; }', markup: '<button id="icon">Alert</button>' }));
  const pseudoResult = await pseudo.run(['--strict', '--widths', '320']);
  status(pseudoResult, 1);
  assert.ok(contrastLine(pseudoResult.stdout, 'element="#icon"'), pseudoResult.stdout);
});

test('opacity and transparent text fill make a control UNMEASURED instead of a guess', async (t) => {
  const sample = await fixture(t, page({
    css: '#faded { opacity: .3; } #ghost { -webkit-text-fill-color: transparent; }',
    markup: '<button id="faded">Faded</button><button id="ghost">Ghost</button>',
  }));
  const result = await sample.run(['--strict', '--widths', '320']);
  status(result, 1);
  assert.match(result.stdout, /^UNMEASURED .*check=contrast element="#faded" — độ mờ/m);
  assert.match(result.stdout, /^UNMEASURED .*check=contrast element="#ghost" — chữ trong suốt/m);
});

const WIDE_TEXT = 'content that is far wider than its box and gets cut off';
const wideBox = (id, style) => `<div id="${id}" tabindex="0" role="region" aria-label="wide content" style="${style}"><div style="width:900px;white-space:nowrap">${WIDE_TEXT}</div></div>`;

// 1ch is the advance of "0" in the selected font. Nine zeros overrun the box by 5px on every platform.
test('bordered clipping uses the padding edge for fitting and cut text', async (t) => {
  for (const [id, overflow, direction, transform] of [
    ['ltr', 'hidden', 'ltr', ''], ['rtl', 'clip', 'rtl', ''],
    ['scaled', 'hidden', 'ltr', 'transform:scale(1.5);transform-origin:left top;'],
  ]) {
    const box = (text) => `<div id="${id}" dir="${direction}" style="overflow:${overflow};width:calc(9ch - 5px);border:20px solid;white-space:nowrap;font:20px/1 monospace;background:#fff;color:#111;${transform}">${text}</div>`;
    const fit = await fixture(t, page({ markup: box('00000000') }));
    status(await fit.run(['--strict', '--widths', '320']), 0);
    const cut = await fixture(t, page({ markup: box('000000000') }));
    const result = await cut.run(['--strict', '--widths', '320']);
    status(result, 1);
    assert.match(result.stdout, new RegExp(`check=reflow element="#${id}" — chữ bị cắt`));
  }
});

test('overflow clip margin extends the clipping edge but does not affect hidden', async (t) => {
  for (const [overflow, margin, expected] of [['clip', 0, 1], ['clip', 10, 0], ['hidden', 10, 1]]) {
    const sample = await fixture(t, page({ markup: `<p id="edge" style="width:calc(9ch - 5px);border:20px solid;white-space:nowrap;font:20px/1 monospace;overflow:${overflow};overflow-clip-margin:${margin}px">000000000</p>` }));
    const result = await sample.run(['--strict', '--widths', '320']);
    status(result, expected);
    if (expected) assert.match(result.stdout, /check=reflow element="#edge" — chữ bị cắt/);
    else assert.doesNotMatch(result.stdout, /check=reflow element="#edge"/);
  }
});

test('overflow clip geometry boxes without an explicit length use zero margin', async (t) => {
  const border = await fixture(t, page({ markup: `<p id="edge" style="width:calc(9ch - 5px);border:20px solid;white-space:nowrap;font:20px/1 monospace;overflow:clip;overflow-clip-margin:border-box">000000000</p>
    <script>if (!CSS.supports('overflow-clip-margin', 'border-box')) document.querySelector('#edge').textContent = 'FIT';</script>` }));
  status(await border.run(['--strict', '--widths', '320']), 0);

  const content = await fixture(t, page({ markup: `<p id="edge" style="width:calc(9ch - 5px);padding:20px;border:20px solid;white-space:nowrap;font:20px/1 monospace;overflow:clip;overflow-clip-margin:content-box">000000000</p>
    <script>if (!CSS.supports('overflow-clip-margin', 'content-box')) document.querySelector('#edge').style.padding = '0';</script>` }));
  const result = await content.run(['--strict', '--widths', '320']);
  status(result, 1);
  assert.match(result.stdout, /check=reflow element="#edge" — chữ bị cắt/);
});

test('text cut mid-line by overflow:hidden at a narrow viewport fails reflow, ellipsis passes', async (t) => {
  const clipped = await fixture(t, page({ markup: wideBox('clip', 'overflow:hidden;width:200px') }));
  const result = await clipped.run(['--strict', '--widths', '320']);
  status(result, 1);
  assert.match(result.stdout, /^✗ .*viewport=320x800 .*check=reflow element="#clip" — chữ bị cắt/m);
  assert.doesNotMatch(result.stdout, /^✗ .*viewport=1280x800 .*check=reflow/m);
  const ellipsis = await fixture(t, page({ markup: '<p id="e" style="overflow:hidden;width:200px;white-space:nowrap;text-overflow:ellipsis">a very long single line of text that will be cut with an ellipsis</p>' }));
  status(await ellipsis.run(['--widths', '320']), 0);
});

test('a visibility:hidden clipping box still fails reflow for a visible child, and passes without visible text', async (t) => {
  const box = (id, inner) => `<div id="${id}" style="visibility:hidden;overflow:hidden;width:60px;white-space:nowrap">${inner}</div>`;
  const long = 'a very long line of text that is cut by the box';
  const cut = await fixture(t, page({ markup: box('shown-child', `<span style="visibility:visible">${long}</span>`) }));
  const result = await cut.run(['--strict', '--widths', '320']);
  status(result, 1);
  assert.match(result.stdout, /^✗ .*check=reflow element="#shown-child" — chữ bị cắt/m);
  const quiet = await fixture(t, page({ markup: box('all-hidden', long) + box('blank-child', '<span style="visibility:visible"> </span>' + long) +
    `<div style="transform:rotate(5deg);pointer-events:none">${box('rotated-hidden', long)}</div>` }));
  const passing = await quiet.run(['--strict', '--widths', '320']);
  status(passing, 0);
  assert.doesNotMatch(passing.stdout, /check=reflow element=/);
});

test('visually hidden text, form fields and empty decorations are not reflow failures; a carousel is UNMEASURED', async (t) => {
  const css = '.sr-only { position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px; overflow: hidden; clip: rect(0,0,0,0); white-space: nowrap; border-width: 0; }' +
    ' #rip { position: relative; overflow: hidden; } #rip::after { content: ""; position: absolute; top: 0; left: -50%; width: 200%; height: 100%; }';
  const benign = await fixture(t, page({
    css,
    markup: '<p>Cart <span class="sr-only">(3 items, total 42 EUR)</span></p>' +
      '<label>Email <input id="em" type="email" value="someone.with.a.long.address@example-company.example"></label>' +
      '<div id="rip">Ripple</div>',
  }));
  const ok = await benign.run(['--widths', '320']);
  status(ok, 0);
  assert.doesNotMatch(ok.stdout, /check=reflow/);
  const carousel = await fixture(t, page({
    css: '.swiper { overflow: hidden; } .wrapper { display: flex; } .slide { flex: 0 0 100%; }',
    markup: '<div class="swiper" id="car"><div class="wrapper"><div class="slide">First slide text</div><div class="slide">Second slide text</div><div class="slide">Third slide text</div></div></div>',
  }));
  const soft = await carousel.run(['--widths', '320']);
  status(soft, 0);
  assert.match(soft.stdout, /^UNMEASURED .*check=reflow element="#car" — chữ nằm ngoài khung cắt/m);
  status(await carousel.run(['--strict', '--widths', '320']), 1);
  const file = await carousel.exceptions([exception(carousel.target, { check: 'reflow', element: '#car' })]);
  const exempt = await carousel.run(['--strict', '--widths', '320', '--exceptions', file]);
  assert.match(exempt.stdout, /^EXEMPTED .*check=reflow element="#car"/m);
});

test('a measured violation is never hidden by an unmeasurable part of the same control', async (t) => {
  const sample = await fixture(t, page({
    css: '#hv:hover { background: #fff; color: #ccc; } [data-tip] { position: relative; }' +
      ' [data-tip]::after { content: attr(data-tip); position: absolute; left: 0; top: 100%; background: #111; color: #fff; opacity: 0; }' +
      ' [data-tip]:hover::after { opacity: 1; }',
    markup: '<button id="hv" data-tip="Delete item">Delete</button>',
  }));
  const result = await sample.run(['--widths', '320']);
  status(result, 1);
  assert.ok(contrastLine(result.stdout, 'state=hover') && contrastLine(result.stdout, 'element="#hv"'), result.stdout);
  assert.match(result.stdout, /^UNMEASURED .*element="#hv" — nội dung giả có nền hoặc định vị riêng/m);
});

test('an overlay pseudo-element with empty content, a filtered ancestor and a transparent iframe are UNMEASURED', async (t) => {
  const overlay = await fixture(t, page({
    css: '#ovh { position: relative; } #ovh:hover::before { content: ""; position: absolute; inset: 0; background: rgba(255,255,255,.9); }',
    markup: '<button id="ovh">Overlay</button>',
  }));
  const overlayResult = await overlay.run(['--strict', '--widths', '320']);
  status(overlayResult, 1);
  assert.match(overlayResult.stdout, /^UNMEASURED .*state=hover check=contrast element="#ovh" — nội dung giả có nền hoặc định vị riêng/m);
  const filtered = await fixture(t, page({ markup: '<div style="filter: contrast(.2)"><button id="flt">Filtered</button></div>' }));
  const filteredResult = await filtered.run(['--strict', '--widths', '320']);
  status(filteredResult, 1);
  assert.match(filteredResult.stdout, /^UNMEASURED .*check=contrast element="#flt" — độ mờ, bộ lọc/m);
  const inner = '<main><button style="background:transparent;color:#222;border:0">Pay</button></main>';
  const frame = await fixture(t, page({ css: 'body { background: #111; }', markup: `<iframe title="pay" width="200" height="80" srcdoc="${inner.replaceAll('"', '&quot;')}"></iframe>` }));
  const frameResult = await frame.run(['--strict', '--widths', '320']);
  status(frameResult, 1);
  assert.match(frameResult.stdout, /^UNMEASURED .*check=contrast element="frame\[1\] .*— khung con không có nền đục/m);
});

test('hidden descendants are not measured and an assigned slot hides its fallback content', async (t) => {
  const hidden = await fixture(t, page({ markup: '<button id="hid">Save<span style="display:none;color:#ddd">Saving</span></button>' }));
  const hiddenResult = await hidden.run(['--strict', '--widths', '320']);
  status(hiddenResult, 0);
  assert.doesNotMatch(hiddenResult.stdout, /^(?:✗|UNMEASURED) .*check=contrast/m);
  const slot = await fixture(t, page({
    markup: `<x-btn id="host">Buy now</x-btn><script>
      const root = document.getElementById('host').attachShadow({ mode: 'open' });
      root.innerHTML = '<button style="background:#fff;color:#111;min-width:48px;min-height:44px"><slot><span style="color:#eee">Default</span></slot></button>';
    </script>`,
  }));
  const slotResult = await slot.run(['--widths', '320']);
  assert.doesNotMatch(slotResult.stdout, /^✗ .*check=contrast/m);
  const dark = await fixture(t, page({
    css: 'x-card { display: block; background: #111; padding: 8px; }',
    markup: `<x-card id="card"><span id="label" style="color:#222">Slotted</span></x-card><script>
      const root = document.getElementById('card').attachShadow({ mode: 'open' });
      root.innerHTML = '<button style="background:transparent;min-width:48px;min-height:44px"><slot></slot></button>';
    </script>`,
  }));
  const darkResult = await dark.run(['--widths', '320']);
  assert.ok(contrastLine(darkResult.stdout, 'state=default'), darkResult.stdout);
});

test('right-to-left text overflowing to the left is cut, and a long page cannot hide a cut line past the scan cap', async (t) => {
  const rtl = await fixture(t, page({ markup: '<p id="rtl" dir="rtl" style="overflow:hidden;width:200px;white-space:nowrap">' + 'abcdefghij '.repeat(12) + '</p>' }));
  const rtlResult = await rtl.run(['--strict', '--widths', '320']);
  status(rtlResult, 1);
  assert.match(rtlResult.stdout, /^✗ .*viewport=320x800 .*check=reflow element="#rtl" — chữ bị cắt/m);
  const paragraphs = Array.from({ length: 260 }, (_, index) => `<p>Para ${index}</p>`).join('\n');
  const long = await fixture(t, page({ markup: `<div style="overflow-x:hidden;width:120px">${paragraphs}<p style="white-space:nowrap">Total due today: 42 EUR</p></div>` }));
  const longResult = await long.run(['--widths', '320']);
  assert.doesNotMatch(longResult.stdout, /^✓/m);
  assert.match(longResult.stdout + longResult.stderr, /^(?:✗|UNMEASURED) .*check=reflow/m);
});

test('text inside a display:contents wrapper is measured, and a page-level `parent` global does not fake a frame', async (t) => {
  const contents = await fixture(t, page({ markup: '<button id="dc"><span style="display:contents;color:#bbb">Quiet label</span></button>' }));
  const contentsResult = await contents.run(['--strict', '--widths', '320']);
  status(contentsResult, 1);
  assert.ok(contrastLine(contentsResult.stdout, 'element="#dc"'), contentsResult.stdout);
  const shadowed = await fixture(t, page({ css: 'html, body { background: transparent; }', markup: '<script>var parent = null;</script>' }));
  const shadowedResult = await shadowed.run(['--strict', '--widths', '320']);
  status(shadowedResult, 0);
  assert.doesNotMatch(shadowedResult.stdout, /khung con không có nền đục/);
});

test('a missing Chromium executable makes the real gate fail UNMEASURED', async (t) => {
  const sample = await fixture(t, page());
  const result = await sample.run(['--strict'], { ...process.env, XT_CHROMIUM: '/missing/xt-chromium' });
  status(result, 2);
  assert.match(result.stderr, /UNMEASURED.*không chạy hết cổng/);
  assert.doesNotMatch(result.stdout, /^✓/m);
});

test('reflow reports only horizontal overflow in nested scrolling regions', async (t) => {
  const sample = await fixture(t, page({
    markup: '<section>' +
      '<div id="auto" tabindex="0" role="region" aria-label="auto scrolling" style="overflow-x:auto;width:200px"><div style="width:400px;height:20px"></div></div>' +
      '<div id="scroll" tabindex="0" role="region" aria-label="forced scrolling" style="overflow-x:scroll;width:200px"><div style="width:400px;height:20px"></div></div>' +
      '<div id="vertical" tabindex="0" role="region" aria-label="vertical content" style="overflow:auto;width:200px;height:40px"><p style="height:160px">Short text</p></div>' +
      '<div id="fits" style="overflow-x:scroll;width:200px">Short text</div></section>',
  }));
  const advisory = await sample.run(['--widths', '320']);
  status(advisory, 0);
  for (const id of ['auto', 'scroll']) {
    assert.match(advisory.stdout, new RegExp(`^UNMEASURED .*check=reflow element="#${id}" — .*cuộn ngang`, 'm'));
  }
  assert.doesNotMatch(advisory.stdout, /check=reflow element="#(?:vertical|fits)"/);
  assert.doesNotMatch(advisory.stdout, /check=reflow element="html"/);
  status(await sample.run(['--strict', '--widths', '320']), 1);
  const file = await sample.exceptions(['auto', 'scroll'].map((id) => exception(sample.target, {
    check: 'reflow', element: '#' + id, reason: 'The table requires horizontal scrolling', evidence: 'reviews/reflow.md',
  })));
  status(await sample.run(['--strict', '--widths', '320', '--exceptions', file]), 0);
});

test('an independently scrolling body is UNMEASURED while viewport overflow is measured once', async (t) => {
  const sample = (rootCss) => page({
    css: `body { width: 200px; overflow-x: auto; } main { width: 500px; } ${rootCss}`,
  }).replace('<body>', '<body id="body-scroll" tabindex="0">');
  for (const rootCss of ['html { overflow: hidden; }', 'body { contain: layout; }']) {
    const independent = await fixture(t, sample(rootCss));
    const result = await independent.run(['--strict', '--widths', '320']);
    status(result, 1);
    assert.match(result.stdout, /^UNMEASURED .*check=reflow element="#body-scroll" — .*cuộn ngang/m);
    assert.doesNotMatch(result.stdout, /check=reflow element="html"/);
  }

  for (const rootCss of ['', 'body { container-type: scroll-state; }', 'html { overflow-x: scroll; } body { overflow-x: visible; }']) {
    const propagated = await fixture(t, sample(rootCss));
    const result = await propagated.run(['--strict', '--widths', '320']);
    status(result, 1);
    assert.match(result.stdout, /^✗ .*check=reflow element="html" — tràn ngang/m);
    assert.doesNotMatch(result.stdout, /^UNMEASURED .*check=reflow/m);
  }
});

test('empty generated content in overflowing clips is UNMEASURED only with visible paint', async (t) => {
  const styles = [
    ['background', 'background-color: #143;'],
    ['outline', 'outline: 4px solid #143;'],
    ['shadow', 'box-shadow: 0 0 2px transparent, 1px 0 3px #143;'],
    ['nested-paint', 'border: 1px solid #143;'],
    ['transparent', 'background-color: rgb(15 53 20 / 0);'],
    ['transparent-outline', 'outline: 4px solid rgb(15 53 20 / 0);'],
    ['transparent-shadow', 'box-shadow: 0 0 2px transparent, inset 2px 0 5px color(srgb 1 0 0 / 0);'],
    ['transparent-border', 'border: 1px solid transparent;'],
    ['no-outline', 'outline: none; outline-color: #143;'],
    ['hidden-paint', 'background-color: #143; opacity: 0;'],
    ['non-generated', 'content: none; background-color: #143;'],
    ['no-overflow', 'width: 80px; background-color: #143;'],
  ];
  const sample = await fixture(t, page({
    css: '.clip { width: 120px; overflow: hidden; }' +
      '.clip::before, #nested-paint span::after { content: ""; display: block; width: 240px; height: 16px; }' +
      '#nested-paint::before { content: none; }' +
      styles.map(([id, rules]) => `${id === 'nested-paint' ? '#nested-paint span::after' : '#' + id + '::before'} { ${rules} }`).join(''),
    markup: styles.map(([id]) => `<div class="clip" id="${id}">${id === 'nested-paint' ? '<span></span>' : ''}</div>`).join(''),
  }));
  const advice = await sample.run(['--widths', '320']);
  status(advice, 0);
  const diagnostics = advice.stdout.split('\n').filter((line) => line.includes('check=reflow'));
  assert.equal(diagnostics.length, 4, advice.stdout);
  for (const [id] of styles.slice(0, 4)) {
    assert.match(advice.stdout, new RegExp(`^UNMEASURED .*check=reflow element="#${id}" — .*nội dung giả`, 'm'));
  }
  status(await sample.run(['--strict', '--widths', '320']), 1);
});

// AUD-A11Y-013: chữ sinh bởi `content` của ::before/::after không có trong Range của DOM nên không đo được vết cắt.
test('generated text of ::before/::after in an overflowing clip is UNMEASURED, not a pass', async (t) => {
  const sample = await fixture(t, page({
    css: '.clip { width: 120px; overflow: hidden; white-space: nowrap; }' +
      '#before::before, #after span::after { content: "Generated label that is wider than the box"; }' +
      '#contents::before { content: "Generated label that is wider than the box"; display: contents; }' +
      '#counter::before { content: counter(item) " generated counter label that is wider"; }' +
      '#faded::before { content: "Generated label that is wider than the box"; opacity: 0; }' +
      '#absent::before { content: "Generated label that is wider than the box"; display: none; }' +
      '#short::before { content: "Ok"; }' +
      // Chuỗi chỉ có khoảng trắng (clearfix) không có chữ để cắt; có nét vẽ thì vẫn là nội dung giả không đo được.
      '#clearfix::before, #clearfix::after { content: " "; display: table; }' +
      '#space-paint::before { content: "  "; display: block; width: 240px; height: 16px; background-color: #143; }' +
      '.wide { width: 400px; height: 8px; }' +
      // Khoảng trắng có gạch chân/gạch ngang vẫn vẽ nét (white-space: pre, NBSP) nên vẫn là nội dung giả không đo được.
      `#deco::before { content: "${' '.repeat(50)}"; white-space: pre; text-decoration: underline; }` +
      `#nbsp::before { content: "${'\\00a0'.repeat(40)}"; text-decoration: line-through; }`,
    markup: '<div class="clip" id="before"></div><div class="clip" id="after"><span></span></div>' +
      '<div class="clip" id="contents"></div><div class="clip" id="counter"></div>' +
      '<div class="clip" id="faded"></div><div class="clip" id="absent"></div><div class="clip" id="short"></div>' +
      '<div class="clip" id="clearfix">Fits<div class="wide"></div></div><div class="clip" id="space-paint"></div>' +
      '<div class="clip" id="deco"></div><div class="clip" id="nbsp"></div>',
  }));
  const advice = await sample.run(['--widths', '320']);
  status(advice, 0);
  const diagnostics = advice.stdout.split('\n').filter((line) => line.includes('check=reflow'));
  assert.equal(diagnostics.length, 7, advice.stdout);
  for (const id of ['before', 'after', 'contents', 'counter']) {
    assert.match(advice.stdout, new RegExp(`^UNMEASURED .*check=reflow element="#${id}" — chữ sinh bởi ::before/::after`, 'm'));
  }
  for (const id of ['space-paint', 'deco', 'nbsp']) {
    assert.match(advice.stdout, new RegExp(`^UNMEASURED .*check=reflow element="#${id}" — .*nội dung giả`, 'm'));
  }
  assert.doesNotMatch(advice.stdout, /check=reflow element="#clearfix"/);
  status(await sample.run(['--strict', '--widths', '320']), 1);
  const cut = await fixture(t, page({
    css: '#mixed { width: 120px; overflow: hidden; white-space: nowrap; } #mixed::before { content: "Generated"; }',
    markup: '<div id="mixed">Real text in the document that is cut by the clipping box edge</div>',
  }));
  const measured = await cut.run(['--widths', '320']);
  status(measured, 1);
  assert.match(measured.stdout, /^✗ .*check=reflow element="#mixed" — chữ bị cắt/m);
});

test('measured cuts take precedence over earlier UNMEASURED results within the 20 diagnostic limit', async (t) => {
  const image = `<img alt="" src="${SAMPLE_IMAGE}" width="400" height="20">`;
  const clips = Array.from({ length: 21 }, (_, index) => `<div id="image-${index}" style="width:120px;overflow:hidden">${image}</div>`);
  const sample = await fixture(t, page({ markup: clips.join('') + wideBox('actual-cut', 'width:120px;overflow:hidden') }));
  const result = await sample.run(['--widths', '320']);
  status(result, 1);
  const diagnostics = result.stdout.split('\n').filter((line) => line.includes('check=reflow'));
  assert.equal(diagnostics.length, 20, result.stdout);
  assert.match(diagnostics[0], /^✗ .*check=reflow element="#actual-cut" — chữ bị cắt/);
});

test('strict checks an unmeasured reflow region beyond the reporting limit', async (t) => {
  const image = `<img alt="" src="${SAMPLE_IMAGE}" width="240" height="20">`;
  const clips = Array.from({ length: 21 }, (_, index) =>
    `<div id="pane-${index}" style="width:120px;overflow:hidden">${image}</div>`);
  const sample = await fixture(t, page({ markup: clips.join('') }));
  const exceptions = await sample.exceptions(clips.slice(0, 20).map((_, index) =>
    exception(sample.target, { check: 'reflow', element: `#pane-${index}` })));
  const result = await sample.run(['--strict', '--widths', '320', '--exceptions', exceptions]);
  status(result, 1);
  assert.match(result.stdout, /21 UNMEASURED \(20 có ngoại lệ, 1 chưa miễn\)/);
});

test('cut text takes precedence over a painted empty pseudo-element', async (t) => {
  const sample = await fixture(t, page({
    css: '.clip { width: 100px; overflow: hidden; white-space: nowrap; }' +
      '.clip::before { content: ""; display: block; width: 160px; height: 16px; background: #143; }',
    markup: `<div class="clip" id="paint"></div><div class="clip" id="both">${WIDE_TEXT}</div>`,
  }));
  const result = await sample.run(['--widths', '320']);
  status(result, 1);
  assert.match(result.stdout, /^UNMEASURED .*check=reflow element="#paint" — .*nội dung giả/m);
  assert.match(result.stdout, /^✗ .*check=reflow element="#both" — chữ bị cắt/m);
  assert.doesNotMatch(result.stdout, /^UNMEASURED .*check=reflow element="#both"/m);
});

test('painted pseudo remains relevant with overridden visibility, ellipsis and an inset content-box clip', async (t) => {
  const sample = await fixture(t, page({
    css: '.clip { width: 100px; overflow: hidden; }' +
      '.clip::before { content: ""; display: block; width: 160px; height: 16px; background: #143; }' +
      '#visibility { visibility: hidden; } #visibility::before { visibility: visible; }' +
      '#ellipsis { text-overflow: ellipsis; }' +
      '#content-edge { overflow: clip; overflow-clip-margin: content-box; padding: 20px; }' +
      '#content-edge::before { width: 110px; }',
    markup: '<div class="clip" id="visibility"></div>' +
      '<div class="clip" id="ellipsis"></div><div class="clip" id="content-edge"></div>',
  }));
  const advice = await sample.run(['--widths', '320']);
  status(advice, 0);
  for (const id of ['visibility', 'ellipsis', 'content-edge']) {
    assert.match(advice.stdout, new RegExp(`^UNMEASURED .*check=reflow element="#${id}" — .*nội dung giả`, 'm'));
  }
  status(await sample.run(['--strict', '--widths', '320']), 1);
});

test('transparent gradients and empty image layers do not count as pseudo paint', async (t) => {
  const sample = await fixture(t, page({
    css: '.clip { width: 100px; overflow: hidden; }' +
      '.clip::after { content: ""; display: block; width: 160px; height: 16px; }' +
      '#clear-gradient::after { background-image: none, linear-gradient(45deg, transparent, color(display-p3 1 0 0 / 0)), radial-gradient(transparent, transparent); }' +
      '#no-images::after { background-image: none, none; }' +
      '#painted-gradient::after { background-image: none, linear-gradient(transparent, #143); }',
    markup: '<div class="clip" id="clear-gradient"></div>' +
      '<div class="clip" id="no-images"></div><div class="clip" id="painted-gradient"></div>',
  }));
  const advice = await sample.run(['--widths', '320']);
  status(advice, 0);
  assert.doesNotMatch(advice.stdout, /check=reflow element="#(?:clear-gradient|no-images)"/);
  assert.match(advice.stdout, /^UNMEASURED .*check=reflow element="#painted-gradient" — .*nội dung giả/m);
});

const shadowPage = (mode, html, style = 'overflow:hidden;width:200px') => page({
  markup: `<div id="outer" tabindex="0" role="region" aria-label="shadow content" style="${style}"><x-wide id="host"></x-wide></div><script>
    const root = document.getElementById('host').attachShadow({ mode: '${mode}' });
    root.innerHTML = ${JSON.stringify(html)};
  </script>`,
});
const WIDE_IN_SHADOW = `<div style="width:900px;white-space:nowrap">${WIDE_TEXT}</div>`;

test('reflow descends into open shadow roots: cut text and a clipper inside the shadow fail, fitting text passes', async (t) => {
  const cut = await fixture(t, shadowPage('open', WIDE_IN_SHADOW));
  const cutResult = await cut.run(['--strict', '--widths', '320']);
  status(cutResult, 1);
  assert.match(cutResult.stdout, /^✗ .*viewport=320x800 .*check=reflow element="#outer" — chữ bị cắt/m);
  assert.match(cutResult.stdout, /^REFLOW .*viewport=320x800 .*shadow_measured=[1-9]\d* shadow_closed_not_measured=0$/m);
  const inner = await fixture(t, shadowPage('open', `<div id="in" style="overflow:hidden;width:200px">${WIDE_IN_SHADOW}</div>`, ''));
  const innerResult = await inner.run(['--strict', '--widths', '320']);
  status(innerResult, 1);
  assert.match(innerResult.stdout, /^✗ .*viewport=320x800 .*check=reflow element="#host >>> div#in" — chữ bị cắt/m);
  const fits = await fixture(t, shadowPage('open', '<p>Short text</p>'));
  const fitsResult = await fits.run(['--strict', '--widths', '320']);
  status(fitsResult, 0);
  assert.doesNotMatch(fitsResult.stdout, /^✗ /m);
  assert.match(fitsResult.stdout, /^REFLOW .*viewport=320x800 .*shadow_measured=[1-9]\d* shadow_closed_not_measured=0$/m);
});

test('reflow checks assigned slot content inside an open shadow clipper', async (t) => {
  const clip = (label) => page({
    markup: `<sample-box id="host"><span>${label}</span></sample-box>
      <script>
        customElements.define("sample-box", class extends HTMLElement {
          connectedCallback() {
            this.attachShadow({ mode: "open" }).innerHTML =
              '<div id="clip" style="overflow:hidden;width:100px;white-space:nowrap;font:20px monospace">' +
              '<slot><span>12345678901234567890</span></slot></div>';
          }
        });
      </script>`,
  });
  const overflow = await fixture(t, clip('12345678901234567890'));
  const clipped = await overflow.run(['--strict', '--widths', '320']);
  status(clipped, 1);
  assert.match(clipped.stdout, /^✗ .*check=reflow element="#host >>> div#clip"/m);
  const fits = await fixture(t, clip('Fits'));
  const safe = await fits.run(['--strict', '--widths', '320']);
  status(safe, 0);
  assert.doesNotMatch(safe.stdout, /check=reflow/);
});

test('distinct idless shadow regions have distinct reflow exception scopes', async (t) => {
  const sample = await fixture(t, page({
    markup: `<sample-box id="host"></sample-box>
      <script>
        customElements.define("sample-box", class extends HTMLElement {
          connectedCallback() {
            this.attachShadow({ mode: "open" }).innerHTML = ["First panel", "Second panel"].map(label =>
              '<div role="region" tabindex="0" aria-label="' + label +
              '" style="width:120px;overflow:auto"><div style="width:240px;height:20px"></div></div>').join("");
          }
        });
      </script>`,
  }));
  const exceptions = await sample.exceptions([
    exception(sample.target, { check: 'reflow', element: '#host >>> div:nth-of-type(1)' }),
  ]);
  const result = await sample.run(['--strict', '--widths', '320', '--exceptions', exceptions]);
  status(result, 1);
  assert.match(result.stdout, /^EXEMPTED .*element="#host >>> div:nth-of-type\(1\)"/m);
  assert.match(result.stdout, /^UNMEASURED .*element="#host >>> div:nth-of-type\(2\)"/m);
  assert.doesNotMatch(result.stdout, /^EXEMPTED .*element="#host >>> div:nth-of-type\(2\)"/m);
});

test('an image sticking out of an overflow:hidden box is UNMEASURED, also inside an open shadow root', async (t) => {
  const img = `<img alt="" src="${SAMPLE_IMAGE}" width="900" height="20">`;
  const light = await fixture(t, page({ markup: `<div id="pic" tabindex="0" role="region" aria-label="picture" style="overflow:hidden;width:200px">${img}</div>` }));
  const lightResult = await light.run(['--strict', '--widths', '320']);
  status(lightResult, 1);
  assert.match(lightResult.stdout, /^UNMEASURED .*check=reflow element="#pic"/m);
  const shadow = await fixture(t, shadowPage('open', img));
  const shadowResult = await shadow.run(['--strict', '--widths', '320']);
  status(shadowResult, 1);
  assert.match(shadowResult.stdout, /^UNMEASURED .*check=reflow element="#outer"/m);
});

test('a closed shadow root cannot be measured: reported not_measured, never a pass', async (t) => {
  const closed = await fixture(t, shadowPage('closed', WIDE_IN_SHADOW));
  const result = await closed.run(['--strict', '--widths', '320']);
  status(result, 1);
  assert.match(result.stdout, /^REFLOW .*viewport=320x800 .*shadow_closed_not_measured=1$/m);
  assert.match(result.stdout, /^UNMEASURED .*check=reflow element="shadow\[closed\]" — not_measured/m);
  assert.doesNotMatch(result.stdout, /^✓/m);
});

const CANVAS_STYLE = '<style>#cv { display:block; width:240px; height:120px; }</style>';

test('--frames: a blank canvas is a violation, a painted canvas passes (UX-VISUAL-008)', async (t) => {
  const blank = await fixture(t, page({ markup: `${CANVAS_STYLE}<canvas id="cv" width="240" height="120" aria-label="chart"></canvas>` }));
  const red = await blank.run(['--frames', '--widths', '320']);
  status(red, 1);
  assert.match(red.stdout, /^✗ .*check=frames element="#cv" — BLANK:/m);
  const paint = '<script>const c=document.getElementById("cv").getContext("2d");for(let x=0;x<240;x+=8){c.fillStyle=`hsl(${x*1.5},80%,50%)`;c.fillRect(x,0,8,120);}</script>';
  const painted = await fixture(t, page({ markup: `${CANVAS_STYLE}<canvas id="cv" width="240" height="120" aria-label="chart"></canvas>${paint}` }));
  const green = await painted.run(['--frames', '--widths', '320']);
  status(green, 0);
  assert.match(green.stdout, /^FRAMES .*viewport=1280x800 .*measured=1 unmeasured=0 exempted=0$/m);
  assert.match(green.stdout, /^FRAMES .*viewport=320x800 .*measured=1 unmeasured=0 exempted=0$/m);
});

test('--frames: data-xt-motion needs real motion, a frozen painted canvas is FROZEN', async (t) => {
  const canvas = '<canvas id="cv" width="240" height="120" data-xt-motion aria-label="scene"></canvas>';
  const base = 'const c=document.getElementById("cv").getContext("2d");';
  const frozen = `<script>${base}c.fillStyle="#18a";c.fillRect(0,0,240,120);c.fillStyle="#fc3";c.fillRect(20,20,60,60);</script>`;
  const stuck = await fixture(t, page({ markup: `${CANVAS_STYLE}${canvas}${frozen}` }));
  const red = await stuck.run(['--frames', '--widths', '320']);
  status(red, 1);
  assert.match(red.stdout, /^✗ .*check=frames element="#cv" — FROZEN:/m);
  const moving = `<script>${base}let n=0;(function tick(){n++;c.fillStyle="#18a";c.fillRect(0,0,240,120);c.fillStyle="#fc3";c.fillRect((n*9)%180,30,60,60);requestAnimationFrame(tick);})();</script>`;
  const alive = await fixture(t, page({ markup: `${CANVAS_STYLE}${canvas}${moving}` }));
  status(await alive.run(['--frames', '--widths', '320']), 0);
});

test('--frames is opt-in: without it a blank canvas does not change the result', async (t) => {
  const blank = await fixture(t, page({ markup: `${CANVAS_STYLE}<canvas id="cv" width="240" height="120" aria-label="chart"></canvas>` }));
  const result = await blank.run(['--widths', '320']);
  status(result, 0);
  assert.doesNotMatch(result.stdout, /^FRAMES /m);
});

const pointerFailures = (stdout, check) => [...new Set(stdout.split('\n')
  .filter((line) => line.startsWith('✗ ') && line.includes(`check=${check} `))
  .map((line) => line.match(/element="([^"]*)"/)[1]))];

test('pointer targets: a narrow crowded icon fails in both dimensions, spaced and inline targets pass', async (t) => {
  const icon = (id, style) => `<button id="${id}" aria-label="${id}" style="min-width:0;min-height:0;padding:0;border:0;${style}">×</button>`;
  const sample = await fixture(t, page({
    markup: `<div style="display:flex">${icon('thin', 'width:12px;height:40px')}${icon('flat', 'width:40px;height:12px')}</div>` +
      `<div style="margin-top:80px">${icon('spaced', 'width:18px;height:18px')}</div><p>Read <a id="inline" href="#x">the rules</a> first.</p>`,
  }));
  const result = await sample.run(['--widths', '320']);
  status(result, 1);
  assert.deepEqual(pointerFailures(result.stdout, 'target-size'), ['#thin', '#flat']);
});

test('a covered control and a fully obscured focus fail; a partly covered control is UNMEASURED', async (t) => {
  const covered = await fixture(t, page({
    markup: '<div style="position:relative;width:200px;height:60px"><button id="under">Pay</button>' +
      '<div style="position:absolute;inset:0;background:#fff"></div></div>',
  }));
  const failing = await covered.run(['--widths', '320']);
  status(failing, 1);
  assert.deepEqual(pointerFailures(failing.stdout, 'obscured'), ['#under']);
  assert.deepEqual(pointerFailures(failing.stdout, 'focus-obscured'), ['#under']);

  const partial = await fixture(t, page({
    markup: '<div style="position:relative;width:200px;height:60px"><button id="half" style="width:200px">Pay</button>' +
      '<div style="position:absolute;top:0;left:0;width:60px;height:60px"></div></div>',
  }));
  const advisory = await partial.run(['--widths', '320']);
  status(advisory, 0);
  assert.match(advisory.stdout, /^UNMEASURED .*check=obscured element="#half"/m);
  status(await partial.run(['--strict', '--widths', '320']), 1);
});

test('an exemption never hides a pointer violation; a hidden 1px control is UNMEASURED and can be exempted', async (t) => {
  const sample = await fixture(t, page({
    markup: '<div style="display:flex"><input id="tick" type="checkbox" aria-label="a" style="margin:0">' +
      '<input type="checkbox" aria-label="b" style="margin:0"></div>' +
      '<input type="checkbox" id="ghost" aria-label="c" style="position:absolute;width:1px;height:1px;appearance:none">',
  }));
  const result = await sample.run(['--widths', '320', '--exceptions',
    await sample.exceptions([
      exception(sample.target, { width: 320, state: 'default', check: 'target-size', element: '#tick' }),
      exception(sample.target, { width: 320, state: 'default', check: 'obscured', element: '#ghost' }),
    ])]);
  status(result, 1);
  assert.match(result.stdout, /^✗ .*viewport=320x800 .*check=target-size element="#tick"/m);
  assert.match(result.stdout, /^EXEMPTED .*check=obscured element="#ghost"/m);
});

test('a skip link shown only on focus is measured, not UNMEASURED', async (t) => {
  const sample = await fixture(t, page({
    css: '.skip { position:absolute; left:-9999px; } .skip:focus { left:8px; top:8px; }',
    markup: '<a class="skip" id="skip" href="#sample">Skip to content</a>',
  }));
  // Tương phản ở trạng thái hover vẫn không đo được liên kết ngoài màn hình; bài này chỉ xét phép đo đích bấm.
  const result = await sample.run(['--widths', '320']);
  status(result, 0);
  assert.doesNotMatch(result.stdout, /check=obscured element="#skip"/);
});

for (const width of [280, 320]) {
  test(`wrapped inline link has no obstruction in the empty space at ${width}px`, async (t) => {
    const sample = await fixture(t, page({
      markup: '<p>Already registered? <a href="#login">Sign in<br>with your account</a></p>',
    }));
    const result = await sample.run(['--widths', String(width), '--strict']);
    status(result, 0);
    assert.doesNotMatch(result.stdout, /check=obscured/);
  });
}

test('text zoom 200% catches rem text cut by a fixed box; px text is outside this measurement', async (t) => {
  const box = (id, size) => `<div id="${id}" style="font-size:${size};overflow:hidden;white-space:nowrap;width:160px">Confirm booking</div>`;
  const sample = await fixture(t, page({ markup: box('scales', '1rem') + box('fixed', '16px') }));
  const result = await sample.run(['--widths', '1280']);
  status(result, 1);
  assert.deepEqual(pointerFailures(result.stdout, 'text-zoom'), ['#scales']);
});

for (const root of [10, 24]) {
  test(`text zoom doubles the computed ${root}px root`, async (t) => {
    const sample = await fixture(t, page({
      css: `html { font-size: ${root}px } div { overflow: hidden; white-space: nowrap; font: 1rem monospace }`,
      markup: `<div id="cut" style="width:${root * 9}px">1234567890</div>
        <div id="fits" style="width:${root * 16}px">1234567890</div>`,
    }));
    const result = await sample.run(['--widths', '1280']);
    status(result, 1);
    assert.deepEqual(pointerFailures(result.stdout, 'text-zoom'), ['#cut']);
  });
}

async function referenceDir(t) {
  const dir = await mkdtemp(join(tmpdir(), 'xt-verify-reference-'));
  t.after(() => rm(dir, { recursive: true, force: true }));
  return dir;
}

test('bitmap: CSS cannot paint the canvas bitmap', async (t) => {
  for (const background of ['linear-gradient(#237,#c65)', 'repeating-linear-gradient(red,blue 10px)']) {
    const sample = await fixture(t, page({ markup: `<canvas id="cv" aria-label="chart" width="240" height="120" style="display:block;background:${background}"></canvas>` }));
    const result = await sample.run(['--frames', '--strict', '--widths', '320']);
    status(result, 1);
    assert.match(result.stdout, /check=frames .*BLANK:/);
  }
});

test('bitmap: distinct routes cannot overwrite another reference', async (t) => {
  const dir = await referenceDir(t);
  const sample = await fixture(t, page());
  const routes = Object.fromEntries(['/a/b', '/a_b', '/', '/index', '/list'].map(path => [path, page({ markup: BLOCK('#27a') })]));
  routes['/a/b'] = page({ markup: BLOCK('#a72') });
  const port = await serve(t, routes);
  const targets = ['/a/b', '/a_b', '/', '/index', '/list?p=1', '/list?p=2', '/list#x'].map(path => `http://127.0.0.1:${port}${path}`);
  const args = ['--reference', dir, '--strict', '--widths', '320'];
  status(await sample.run([...args, '--update-reference'], process.env, targets), 0);
  assert.equal((await readdir(dir)).length, targets.length * 2);
  routes['/a/b'] = routes['/a_b'];
  const result = await sample.run(args, process.env, targets.slice(0, 2));
  status(result, 1);
  assert.match(result.stdout, /check=reference .*DIFF:/);
});

const BLOCK = (color) => `<div style="width:200px;max-width:100%;height:120px;background:${color}" aria-hidden="true"></div>`;

test('--reference: update writes images, then the same page matches and a changed page is a violation', async (t) => {
  const dir = await referenceDir(t);
  const same = await fixture(t, page({ markup: BLOCK('#27a') }));
  const update = await same.run(['--reference', dir, '--update-reference', '--widths', '320']);
  status(update, 0);
  assert.match(update.stdout, /^REFERENCE .*viewport=1280x800 .* updated$/m);
  assert.match(update.stdout, /^REFERENCE .*viewport=320x800 .* updated$/m);
  const match = await same.run(['--reference', dir, '--widths', '320']);
  status(match, 0);
  assert.match(match.stdout, /^REFERENCE .*viewport=1280x800 .*measured=1 unmeasured=0 exempted=0$/m);
  const changed = await fixture(t, page({ markup: BLOCK('#a72') }));
  const red = await changed.run(['--reference', dir, '--widths', '320']);
  status(red, 1);
  assert.match(red.stdout, /^✗ .*check=reference element="page" — DIFF: [\d.]+ % điểm ảnh lệch/m);
  const loose = await changed.run(['--reference', dir, '--max-diff', '1', '--widths', '320']);
  status(loose, 0);
});

test('--reference: a page of another size is SIZE, a missing reference is UNMEASURED and never auto-created', async (t) => {
  const dir = await referenceDir(t);
  const missing = await fixture(t, page({ markup: BLOCK('#27a') }));
  const none = await missing.run(['--reference', dir, '--strict', '--widths', '320']);
  status(none, 1);
  assert.match(none.stdout, /^UNMEASURED .*check=reference element="page" — chưa có ảnh tham chiếu/m);
  status(await missing.run(['--reference', dir, '--update-reference', '--widths', '320']), 0);
  const taller = await fixture(t, page({ markup: `${BLOCK('#27a')}<div style="height:1200px" aria-hidden="true"></div>` }));
  const size = await taller.run(['--reference', dir, '--widths', '320']);
  status(size, 1);
  assert.match(size.stdout, /^✗ .*check=reference element="page" — SIZE: ảnh \d+x\d+ khác ảnh tham chiếu \d+x\d+/m);
});

test('--reference: bad options fail before the browser launches', async (t) => {
  const sample = await fixture(t, page());
  status(await sample.run(['--update-reference']), 2);
  status(await sample.run(['--reference', 'x', '--max-diff', '2']), 2);
  status(await sample.run(['--reference', 'x', '--max-diff', 'abc']), 2);
});

test('--frames: a video without frames is UNMEASURED, strict fails until exempted', async (t) => {
  const video = await fixture(t, page({ markup: '<video id="v" width="240" height="120" aria-label="clip"></video>' }));
  const result = await video.run(['--frames', '--strict', '--widths', '320']);
  status(result, 1);
  assert.match(result.stdout, /^UNMEASURED .*check=frames element="#v" — video chưa có khung hình/m);
});

test('--frames: shadow media exceptions identify the host and the element', async (t) => {
  const sample = await fixture(t, page({
    markup: `<x-chart id="left"></x-chart><x-chart id="right"></x-chart><script>
      for (const host of document.querySelectorAll('x-chart')) {
        host.attachShadow({ mode: 'open' }).innerHTML =
          '<canvas id="cv" aria-label="Chart" width="0" style="width:240px;height:120px"></canvas>';
      }
    </script>`,
  }));
  const flags = ['--frames', '--strict', '--widths', '1280'];
  const entries = (element) => [
    exception(sample.target, { width: 1280, check: 'frames', element }),
  ];
  const legacy = await sample.run([...flags, '--exceptions', await sample.exceptions(entries('shadow'))]);
  status(legacy, 1);
  assert.match(legacy.stdout, /^FRAMES .*measured=0 unmeasured=2 exempted=0$/m);
  const exact = await sample.run([...flags, '--exceptions', await sample.exceptions(entries('#left >>> #cv'))]);
  status(exact, 1);
  assert.match(exact.stdout, /^EXEMPTED .*check=frames element="#left >>> #cv"/m);
  assert.match(exact.stdout, /^UNMEASURED .*check=frames element="#right >>> #cv"/m);
  assert.match(exact.stdout, /^FRAMES .*measured=0 unmeasured=2 exempted=1$/m);
});

test('--frames: nested iframe exceptions follow the owner path even when attach order changes', async (t) => {
  const canvas = '<canvas id=cv width=0 aria-label=Chart style=width:240px;height:120px></canvas>';
  const embed = `<iframe id="inner" title="Inner frame" srcdoc="${canvas}"></iframe>`;
  for (const order of [['left', 'right'], ['right', 'left']]) {
    const sample = await fixture(t, page({
      markup: `<div id="left"></div><div id="right"></div><script>
        for (const id of ${JSON.stringify(order)}) {
          const root = document.getElementById(id).attachShadow({ mode: 'open' });
          const frame = document.createElement('iframe');
          frame.id = 'outer';
          frame.title = id + ' frame';
          frame.srcdoc = ${JSON.stringify(embed)};
          root.append(frame);
        }
      </script>`,
    }));
    const exceptions = await sample.exceptions([
      exception(sample.target, { width: 1280, check: 'frames', element: 'frame[#left >>> #outer] frame[#inner] #cv' }),
    ]);
    const result = await sample.run(['--frames', '--strict', '--widths', '1280', '--exceptions', exceptions]);
    status(result, 1);
    assert.match(result.stdout, /^EXEMPTED .*check=frames element="frame\[#left >>> #outer\] frame\[#inner\] #cv"/m);
    assert.match(result.stdout, /^UNMEASURED .*check=frames element="frame\[#right >>> #outer\] frame\[#inner\] #cv"/m);
    assert.match(result.stdout, /^FRAMES .*measured=0 unmeasured=2 exempted=1$/m);
  }
});

test('--frames: animated CSS cannot make a frozen video pass', async (t) => {
  const css = `video {
    display: block; width: 240px; height: 150px; object-fit: contain;
    background-image: repeating-linear-gradient(black 0 60px, white 60px 120px);
    background-size: 100% 240px; animation: move 1s linear infinite;
  }
  @keyframes move { from { background-position: 0 0; } to { background-position: 0 120px; } }`;
  const video = (moving) => page({ css, markup: `
    <video id="clip" autoplay muted playsinline data-xt-motion aria-label="Video">
      <track kind="captions" srclang="en" label="English" src="data:text/vtt,WEBVTT%0A%0A">
    </video>
    <script>
      const clip = document.querySelector('#clip');
      const source = Object.assign(document.createElement('canvas'), { width: 160, height: 80 });
      const ctx = source.getContext('2d');
      let step = 0;
      function paint() {
        ctx.fillStyle = 'red';
        ctx.fillRect(0, 0, 160, 80);
        if (${moving}) {
          ctx.fillStyle = 'blue';
          ctx.fillRect((step++ * 17) % 120, 0, 40, 80);
        }
      }
      paint();
      clip.srcObject = source.captureStream(30);
      setInterval(paint, 32);
    </script>`,
  });
  const flags = ['--frames', '--strict', '--widths', '1280'];
  const frozen = await fixture(t, video(false));
  const red = await frozen.run(flags);
  status(red, 1);
  assert.match(red.stdout, /^✗ .*check=frames element="#clip" — FROZEN:/m);
  const live = await fixture(t, video(true));
  const green = await live.run(flags);
  status(green, 0);
  assert.match(green.stdout, /^FRAMES .*measured=1 unmeasured=0 exempted=0$/m);
});

test('--frames: a video below the viewport starts when scrolled into view', async (t) => {
  const sample = await fixture(t, page({
    markup: `
      <div style="height:1400px" aria-hidden="true"></div>
      <video id="clip" width="240" height="120" autoplay muted playsinline data-xt-motion aria-label="Video">
        <track kind="captions" srclang="en" label="English" src="data:text/vtt,WEBVTT%0A%0A">
      </video>
      <script>
        const clip = document.getElementById('clip');
        const source = Object.assign(document.createElement('canvas'), { width: 160, height: 80 });
        const ctx = source.getContext('2d');
        let step = 0;
        function paint() {
          ctx.fillStyle = 'red';
          ctx.fillRect(0, 0, 160, 80);
          ctx.fillStyle = 'blue';
          ctx.fillRect((step++ * 17) % 120, 0, 40, 80);
        }
        const observer = new IntersectionObserver(([entry]) => {
          if (!entry.isIntersecting) return;
          observer.disconnect();
          paint();
          clip.srcObject = source.captureStream(30);
          setInterval(paint, 32);
        });
        observer.observe(clip);
      </script>`,
  }));
  const result = await sample.run(['--frames', '--strict', '--widths', '1280']);
  status(result, 0);
  assert.match(result.stdout, /^FRAMES .*measured=1 unmeasured=0 exempted=0$/m);
});

test('focus covered by a fixed bar without scrolling is caught', async (t) => {
  const sample = await fixture(t, page({
    css: '.bar{position:fixed;left:0;right:0;bottom:0;height:160px;background:#fff} a{display:block;height:24px;margin:12px 0}',
    markup: Array.from({ length: 30 }, (_, i) => `<a href="#x" id="l${i}">link ${i}</a>`).join('') + '<div class="bar"></div><div style="height:900px"></div>',
  }));
  const result = await sample.run(['--widths', '320', '--limit', '100']);
  status(result, 1);
  assert.match(result.stdout + result.stderr, /focus-obscured/);
});

test('text below the ADR-0213 ratio fails', async (t) => {
  const sample = await fixture(t, page({ css: '#g{color:#757575} #g:hover,#g:focus-visible{color:#fff}', markup: '<button id="g">Gray</button>' }));
  status(await sample.run(['--widths', '320']), 1);
});

test('a region text zoom cannot measure keeps --strict red', async (t) => {
  const sample = await fixture(t, page({
    markup: '<div style="width:200px;overflow:hidden;white-space:nowrap"><span style="margin-left:8rem">95k</span></div>',
  }));
  const result = await sample.run(['--strict', '--widths', '320']);
  status(result, 1);
  assert.match(result.stdout + result.stderr, /check=text-zoom/);
});
