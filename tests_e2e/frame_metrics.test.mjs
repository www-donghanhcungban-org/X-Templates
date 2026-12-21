// Bài kiểm đỏ/xanh cho frame-metrics.mjs (UX-VISUAL-008, T-5781): mỗi ca có khung tổng hợp tất định, không trình duyệt.
import assert from 'node:assert/strict';
import test from 'node:test';

import {
  DEFAULTS,
  diffRatio,
  evaluateFrames,
  meanAbsDelta,
  sceneHash,
  temporalVariance,
  textBoxOverlaps,
  uniformRatio
} from '../framework/templates/ui-gates/frame-metrics.mjs';

const W = 64;
const H = 64;

test('alpha alone can distinguish a moving stroke from a transparent canvas', () => {
  for (const color of [0, 128, 255]) {
    const frames = [0, 1].map(offset => {
      const data = new Uint8Array(8).fill(color);
      data[3] = offset * 255;
      data[7] = 255 - data[3];
      return { width: 2, height: 1, data };
    });
    assert.equal(evaluateFrames({ frames, expectMotion: true }).status, 'PASS');
  }
});

test('bitmap: invalid RGBA and numeric options never yield a verdict', () => {
  const a = { width: 1, height: 1, data: Uint8Array.of(255, 0, 0, 255) };
  for (const data of ['oops', [1, 2, 3, 4], new Float32Array(4), new Int8Array(4)]) {
    assert.throws(() => diffRatio(a, { ...a, data }), TypeError);
  }
  assert.equal(diffRatio(a, { ...a, data: new Uint8ClampedArray(a.data) }), 0);
  for (const key of Object.keys(DEFAULTS)) {
    for (const value of [NaN, Infinity, -1, null, '0', ...(key === 'minTemporalVariance' ? [] : [256])]) {
      assert.throws(() => evaluateFrames({ renderA: a, renderB: a, thresholds: { [key]: value } }), RangeError);
    }
  }
  assert.throws(() => diffRatio(a, a, NaN), RangeError);
  assert.throws(() => textBoxOverlaps([], Infinity), RangeError);
});

function frame(fill) {
  const data = new Uint8Array(W * H * 4);
  for (let y = 0; y < H; y += 1) {
    for (let x = 0; x < W; x += 1) {
      const [r, g, b] = fill(x, y);
      const i = (y * W + x) * 4;
      data[i] = r;
      data[i + 1] = g;
      data[i + 2] = b;
      data[i + 3] = 255;
    }
  }
  return { width: W, height: H, data };
}

const black = () => frame(() => [0, 0, 0]);
const white = () => frame(() => [255, 255, 255]);
const gradient = () => frame((x, y) => [(x * 4) % 256, (y * 4) % 256, ((x + y) * 2) % 256]);
// Hình vuông 16x16 đổi chỗ theo bước: cảnh có chuyển động thật.
const square = (step) =>
  frame((x, y) => (x >= step * 8 && x < step * 8 + 16 && y >= 24 && y < 40 ? [240, 60, 60] : [20, 30, 80]));

function noise(seed) {
  let s = seed >>> 0;
  return frame(() => {
    s = (Math.imul(s, 1664525) + 1013904223) >>> 0;
    return [s & 255, (s >> 8) & 255, (s >> 16) & 255];
  });
}

function withPixels(base, count, value) {
  const data = Uint8Array.from(base.data);
  for (let p = 0; p < count; p += 1) data[p * 4] = value;
  return { width: base.width, height: base.height, data };
}

test('canvas đen phải đỏ: BLANK', () => {
  const result = evaluateFrames({ frames: [black()] });
  assert.equal(result.status, 'FAIL');
  assert.deepEqual(result.findings.map((f) => f.code), ['BLANK']);
  assert.equal(uniformRatio(black()), 1);
});

test('canvas trắng cũng đỏ: một màu duy nhất', () => {
  assert.equal(evaluateFrames({ frames: [white()] }).findings[0].code, 'BLANK');
});

test('cảnh có nội dung xanh', () => {
  const result = evaluateFrames({ frames: [gradient()] });
  assert.equal(result.status, 'PASS');
  assert.ok(result.metrics.uniformRatio < DEFAULTS.blankMaxRatio);
});

test('cảnh đáng lẽ chuyển động mà đứng yên phải đỏ: FROZEN', () => {
  const result = evaluateFrames({ frames: [square(1), square(1), square(1)], expectMotion: true });
  assert.equal(result.status, 'FAIL');
  assert.deepEqual(result.findings.map((f) => f.code), ['FROZEN']);
  assert.equal(temporalVariance([square(1), square(1)]), 0);
});

test('cảnh chuyển động thật xanh', () => {
  const result = evaluateFrames({ frames: [square(0), square(1), square(2), square(3)], expectMotion: true });
  assert.equal(result.status, 'PASS');
  assert.ok(result.metrics.temporalVariance > DEFAULTS.minTemporalVariance);
});

test('đòi đo chuyển động mà chỉ có một khung: UNMEASURED, không xanh giả', () => {
  const result = evaluateFrames({ frames: [square(1)], expectMotion: true });
  assert.equal(result.status, 'UNMEASURED');
  assert.deepEqual(result.unmeasured.map((u) => u.code), ['MOTION']);
});

test('hai lần dựng cùng đầu vào giống hệt: xanh và băm bằng nhau', () => {
  const a = noise(7);
  const b = noise(7);
  const result = evaluateFrames({ frames: [a], renderA: a, renderB: b });
  assert.equal(result.status, 'PASS');
  assert.equal(result.metrics.renderHashEqual, true);
  assert.equal(sceneHash(a), sceneHash(b));
});

test('hai lần dựng khác nhau quá ngưỡng phải đỏ: NONDETERMINISTIC', () => {
  const result = evaluateFrames({ frames: [noise(7)], renderA: noise(7), renderB: noise(8) });
  assert.equal(result.status, 'FAIL');
  assert.ok(result.findings.some((f) => f.code === 'NONDETERMINISTIC'));
  assert.equal(result.metrics.renderHashEqual, false);
});

test('lệch dưới ngưỡng điểm ảnh hoặc dưới ngưỡng tỉ lệ vẫn xanh, vượt thì đỏ', () => {
  const base = gradient();
  // Lệch 4 mức (dưới pixelTolerance 8): không tính là điểm ảnh khác.
  assert.equal(evaluateFrames({ frames: [base], renderA: base, renderB: withPixels(base, 1, base.data[0] + 4) }).status, 'PASS');
  // 1 điểm ảnh lệch mạnh trên 4096: 0,024 % < 0,1 %.
  assert.equal(evaluateFrames({ frames: [base], renderA: base, renderB: withPixels(base, 1, 255) }).status, 'PASS');
  // 10 điểm ảnh lệch mạnh: 0,244 % > 0,1 %.
  const over = evaluateFrames({ frames: [base], renderA: base, renderB: withPixels(base, 10, 255) });
  assert.equal(over.status, 'FAIL');
  assert.ok(over.metrics.renderDiffRatio > DEFAULTS.maxRenderDiffRatio);
});

test('đòi đo tất định mà thiếu một lần dựng: UNMEASURED', () => {
  const result = evaluateFrames({ frames: [gradient()], expectDeterministic: true, renderA: gradient() });
  assert.equal(result.status, 'UNMEASURED');
  assert.deepEqual(result.unmeasured.map((u) => u.code), ['DETERMINISM']);
});

test('hộp chữ chồng nhau phải đỏ, kề nhau hoặc chạm nhẹ thì xanh', () => {
  const overlapping = [
    { id: 'tiêu đề', x: 0, y: 0, width: 100, height: 20 },
    { id: 'nhãn', x: 50, y: 5, width: 100, height: 20 }
  ];
  const result = evaluateFrames({ frames: [gradient()], boxes: overlapping });
  assert.equal(result.status, 'FAIL');
  assert.deepEqual(result.findings.map((f) => f.code), ['TEXT_OVERLAP']);
  const adjacent = [
    { id: 'a', x: 0, y: 0, width: 50, height: 20 },
    { id: 'b', x: 50, y: 0, width: 50, height: 20 }
  ];
  assert.deepEqual(textBoxOverlaps(adjacent), []);
  const graze = [
    { id: 'a', x: 0, y: 0, width: 100, height: 100 },
    { id: 'b', x: 99, y: 99, width: 100, height: 100 }
  ];
  assert.deepEqual(textBoxOverlaps(graze), []);
});

test('không có đầu vào nào: UNMEASURED, không xanh vì không đo', () => {
  assert.equal(evaluateFrames({}).status, 'UNMEASURED');
});

test('ngưỡng ghi đè được và vẫn tất định', () => {
  const a = noise(3);
  const b = withPixels(a, 10, 255);
  assert.equal(evaluateFrames({ frames: [a], renderA: a, renderB: b }).status, 'FAIL');
  assert.equal(
    evaluateFrames({ frames: [a], renderA: a, renderB: b, thresholds: { maxRenderDiffRatio: 0.01 } }).status,
    'PASS'
  );
  assert.deepEqual(evaluateFrames({ frames: [a], renderA: a, renderB: b }), evaluateFrames({ frames: [a], renderA: a, renderB: b }));
});

test('băm đổi khi một điểm ảnh đổi; số đo cơ bản đúng', () => {
  const a = gradient();
  const b = withPixels(a, 1, a.data[0] ^ 0xff);
  assert.notEqual(sceneHash(a), sceneHash(b));
  assert.equal(meanAbsDelta(a, a), 0);
  assert.ok(meanAbsDelta(a, b) > 0);
  assert.equal(diffRatio(a, a), 0);
});

test('đầu vào sai ném TypeError thay vì cho kết quả', () => {
  assert.throws(() => uniformRatio({ width: 2, height: 2, data: new Uint8Array(3) }), TypeError);
  assert.throws(() => meanAbsDelta(gradient(), { width: 2, height: 2, data: new Uint8Array(16) }), TypeError);
  assert.throws(() => temporalVariance([gradient()]), TypeError);
});
