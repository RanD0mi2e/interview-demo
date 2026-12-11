// 主线程：只做三件事——把 canvas 控制权交给 Worker、转发输入、展示对照组
const canvas = document.getElementById('board');

// ① 把 canvas 的绘制控制权转移出去。之后主线程不能再对它 getContext / 改 width
const offscreen = canvas.transferControlToOffscreen();
const worker = new Worker(new URL('./render-worker.js', import.meta.url), { type: 'module' });

// OffscreenCanvas 是 Transferable，必须放进第二个参数里“转移”而不是拷贝
worker.postMessage(
  { type: 'init', canvas: offscreen, width: canvas.clientWidth, height: canvas.clientHeight, dpr: devicePixelRatio },
  [offscreen],
);

// ② 尺寸变化 → 通知 Worker 自己去改 canvas.width/height
new ResizeObserver(([entry]) => {
  const { width, height } = entry.contentRect;
  worker.postMessage({ type: 'resize', width, height, dpr: devicePixelRatio });
}).observe(canvas);

// ③ 输入只能在主线程收到，转发给 Worker（命中检测在 Worker 里做）
canvas.addEventListener('pointerdown', (e) => {
  worker.postMessage({ type: 'pointer', x: e.offsetX, y: e.offsetY });
});

// Worker 每秒回报一次帧率；主线程阻塞期间这些消息会排队，恢复后一次性到达
window.fpsLog = [];
const status = document.getElementById('status');
worker.onmessage = ({ data }) => {
  if (data.type === 'fps') {
    window.fpsLog.push(data);
    status.textContent = `worker fps: ${data.fps}`;
  }
};

// 对照组：主线程 rAF 逐帧改 DOM，主线程一阻塞它就停
const spinner = document.getElementById('mainSpinner');
requestAnimationFrame(function spin(t) {
  spinner.style.transform = `rotate(${t / 5}deg)`;
  requestAnimationFrame(spin);
});

// 模拟主线程长任务
document.getElementById('block').addEventListener('click', () => {
  const end = performance.now() + 3000;
  while (performance.now() < end) { /* busy wait */ }
});
