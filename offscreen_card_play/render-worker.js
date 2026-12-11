// 渲染 Worker：持有 OffscreenCanvas，用 WebGL2 + rAF 逐帧绘制，完全不依赖主线程

const CARD_W = 90, CARD_H = 130;
const COLORS = [
  [0.91, 0.30, 0.24], [0.20, 0.60, 0.86], [0.18, 0.80, 0.44],
  [0.95, 0.77, 0.06], [0.61, 0.35, 0.71],
];

let canvas, gl, u;              // OffscreenCanvas、WebGL2 上下文、uniform 位置
let cssW = 0, cssH = 0, dpr = 1;

// ---------- 动画状态：每张牌 = 当前位姿 + 可选的补间 ----------
let cards = COLORS.map((color, id) => ({
  id, color, played: false, x: 0, y: 0, rot: 0, scale: 1, tween: null,
}));

const easeOutCubic = (p) => 1 - (1 - p) ** 3;

function tweenTo(card, to, duration) {
  card.tween = {
    from: { x: card.x, y: card.y, rot: card.rot, scale: card.scale },
    to, start: performance.now(), duration,
  };
}

// 手牌扇形排布在底部
function layoutHand() {
  const hand = cards.filter((c) => !c.played);
  hand.forEach((c, i) => {
    const k = i - (hand.length - 1) / 2;
    tweenTo(c, { x: cssW / 2 + k * 70, y: cssH - 90 + Math.abs(k) * 8, rot: k * 0.12, scale: 1 }, 350);
  });
}

// 出牌：飞到中央、放大、转一圈，剩下的手牌重新排布
function playCard(card) {
  card.played = true;
  const pileSize = cards.filter((c) => c.played).length;
  cards = [...cards.filter((c) => c !== card), card]; // 移到数组末尾 = 画在最上层
  tweenTo(card, {
    x: cssW / 2 + (pileSize - 1) * 8,
    y: cssH * 0.38,
    rot: card.rot + Math.PI * 2 + (Math.random() - 0.5) * 0.4,
    scale: 1.4,
  }, 700);
  layoutHand();
}

// 基于时间而不是基于帧数推进：掉帧时动画不会变慢，只是少画几帧
function update(now) {
  for (const c of cards) {
    const tw = c.tween;
    if (!tw) continue;
    const p = Math.min(1, Math.max(0, (now - tw.start) / tw.duration));
    const e = easeOutCubic(p);
    for (const k of ['x', 'y', 'rot', 'scale']) c[k] = tw.from[k] + (tw.to[k] - tw.from[k]) * e;
    if (p === 1) c.tween = null;
  }
}

// 命中检测：把点击点变换到牌的局部坐标系，从最上层往下找
function hitTest(x, y) {
  for (let i = cards.length - 1; i >= 0; i--) {
    const c = cards[i];
    if (c.played) continue;
    const dx = x - c.x, dy = y - c.y;
    const cos = Math.cos(-c.rot), sin = Math.sin(-c.rot);
    const lx = cos * dx - sin * dy, ly = sin * dx + cos * dy;
    if (Math.abs(lx) <= (CARD_W * c.scale) / 2 && Math.abs(ly) <= (CARD_H * c.scale) / 2) return c;
  }
  return null;
}

// ---------- WebGL2：一个单位四边形 + 每张牌一次 draw call ----------
const VS = `#version 300 es
in vec2 a_pos;                       // 单位正方形 [-0.5, 0.5]
uniform vec2 u_res, u_center, u_size;
uniform float u_rot;
out vec2 v_uv;
void main() {
  v_uv = a_pos + 0.5;
  vec2 p = a_pos * u_size;
  float c = cos(u_rot), s = sin(u_rot);
  p = vec2(c * p.x - s * p.y, s * p.x + c * p.y) + u_center;   // 旋转 + 平移（CSS 像素）
  vec2 clip = p / u_res * 2.0 - 1.0;                             // CSS 像素 → 裁剪空间
  gl_Position = vec4(clip.x, -clip.y, 0.0, 1.0);
}`;

const FS = `#version 300 es
precision highp float;   // 与顶点着色器默认精度一致，否则共享的 u_size 会链接失败
in vec2 v_uv;
uniform vec4 u_color;
uniform vec2 u_size;
out vec4 outColor;
void main() {
  vec2 p = (v_uv - 0.5) * u_size;
  float r = min(10.0, min(u_size.x, u_size.y) * 0.25);
  float d = length(max(abs(p) - (u_size * 0.5 - r), 0.0)) - r;   // 圆角矩形 SDF
  if (d > 0.0) discard;
  outColor = d > -4.0 ? vec4(1.0) : u_color;                     // 4px 白边
}`;

function compile(type, src) {
  const s = gl.createShader(type);
  gl.shaderSource(s, src);
  gl.compileShader(s);
  if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
  return s;
}

function initGL() {
  gl = canvas.getContext('webgl2', { antialias: true });
  const prog = gl.createProgram();
  gl.attachShader(prog, compile(gl.VERTEX_SHADER, VS));
  gl.attachShader(prog, compile(gl.FRAGMENT_SHADER, FS));
  gl.linkProgram(prog);
  if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(prog));
  gl.useProgram(prog);

  const buf = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, buf);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-0.5, -0.5, 0.5, -0.5, -0.5, 0.5, 0.5, 0.5]), gl.STATIC_DRAW);
  const aPos = gl.getAttribLocation(prog, 'a_pos');
  gl.enableVertexAttribArray(aPos);
  gl.vertexAttribPointer(aPos, 2, gl.FLOAT, false, 0, 0);

  u = Object.fromEntries(['u_res', 'u_center', 'u_size', 'u_rot', 'u_color']
    .map((n) => [n, gl.getUniformLocation(prog, n)]));
}

function drawQuad(x, y, w, h, rot, [r, g, b]) {
  gl.uniform2f(u.u_center, x, y);
  gl.uniform2f(u.u_size, w, h);
  gl.uniform1f(u.u_rot, rot);
  gl.uniform4f(u.u_color, r, g, b, 1);
  gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
}

function draw(now) {
  gl.viewport(0, 0, canvas.width, canvas.height);
  gl.clearColor(0.04, 0.24, 0.18, 1);
  gl.clear(gl.COLOR_BUFFER_BIT);
  gl.uniform2f(u.u_res, cssW, cssH);

  for (const c of cards) {
    const bob = c.played || c.tween ? 0 : Math.sin(now / 400 + c.id) * 4; // 手牌待机时轻微浮动
    drawQuad(c.x, c.y + bob, CARD_W * c.scale, CARD_H * c.scale, c.rot, c.color);
  }
  // 左上角的“Worker 心跳”：一直在转，说明 Worker 的帧循环没停
  drawQuad(30, 30, 28, 28, now / 300, [1, 1, 1]);
}

// ---------- 帧循环 ----------
let frames = 0, lastReport = 0;

function frame(now) {
  update(now);
  draw(now);
  // 回调返回后，这一帧由 OffscreenCanvas 隐式提交给显示合成器（Viz），
  // 不经过渲染主线程，也不需要调用任何 commit()。

  frames++;
  if (now - lastReport >= 1000) {
    postMessage({ type: 'fps', fps: Math.round((frames * 1000) / (now - lastReport)), at: Date.now() });
    frames = 0;
    lastReport = now;
  }
  requestAnimationFrame(frame); // 专用 Worker 中可用，与显示器 vsync 对齐
}

function resize(width, height, ratio) {
  cssW = width;
  cssH = height;
  dpr = ratio;
  canvas.width = Math.round(cssW * dpr);   // 实际像素 = CSS 尺寸 × dpr，保证高清
  canvas.height = Math.round(cssH * dpr);
}

// ---------- 来自主线程的消息 ----------
onmessage = ({ data }) => {
  switch (data.type) {
    case 'init':
      canvas = data.canvas;
      resize(data.width, data.height, data.dpr);
      initGL();
      for (const c of cards) { c.x = cssW / 2; c.y = cssH + CARD_H; } // 从屏幕下方“发牌”
      layoutHand();
      requestAnimationFrame(frame);
      break;
    case 'resize':
      if (!canvas) return;
      resize(data.width, data.height, data.dpr);
      layoutHand();
      break;
    case 'pointer': {
      const card = hitTest(data.x, data.y);
      if (card) playCard(card);
      break;
    }
  }
};
