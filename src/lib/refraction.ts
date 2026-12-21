// 用圆角矩形的有向距离计算凸起的玻璃边缘。R / G 保存横向和纵向偏移量。
function rimMap(width: number, height: number) {
	const canvas = document.createElement('canvas');
	canvas.width = width;
	canvas.height = height;
	const ctx = canvas.getContext('2d');
	if (!ctx) return;
	const map = ctx.createImageData(width, height);
	const radius = height / 2;
	for (let y = 0; y < height; y++) {
		for (let x = 0; x < width; x++) {
			const dx = x + 0.5 - Math.min(width - radius, Math.max(radius, x + 0.5));
			const dy = y + 0.5 - radius;
			const distance = Math.hypot(dx, dy);
			const bevel = Math.max(0, 1 - Math.abs(radius - distance) / 12);
			const bend = (126 * bevel ** 2) / Math.max(1, distance);
			const i = (y * width + x) * 4;
			map.data[i] = 128 - dx * bend;
			map.data[i + 1] = 128 - dy * bend;
			map.data[i + 3] = 255;
		}
	}
	ctx.putImageData(map, 0, 0);
	return canvas.toDataURL();
}

export function setupRefraction() {
	const scene = document.querySelector<HTMLElement>('.hero > .hero-backdrop');
	const header = document.querySelector<HTMLElement>('.site-nav');
	if (!scene || !header || !scene.querySelector('.hero-photo')) return;
	if (!('ResizeObserver' in window) || !('SVGFEDisplacementMapElement' in window)) return;
	const reduced = matchMedia('(prefers-reduced-motion: reduce)');
	const layers = Array.from(document.querySelectorAll<HTMLElement>('[data-lens]')).map((host) => {
		const id = host.dataset.lens;
		const copy = scene.cloneNode(true) as HTMLElement;
		const lens = document.createElement('div');
		lens.className = 'lens';
		lens.setAttribute('aria-hidden', 'true');
		lens.append(copy);
		host.prepend(lens);
		const image = document.querySelector<SVGFEImageElement>(`#${id} feImage`)!;
		let size = '';
		function resize() {
			// 导航收缩时沿用展开尺寸的折射图，避免每帧重绘画布。
			if (host === header && host.clientWidth !== header.parentElement!.clientWidth) return;
			const w = host.clientWidth;
			const h = host.clientHeight;
			if (!w || !h || size === w + ':' + h) return;
			const url = rimMap(w, h);
			if (!url) return;
			size = w + ':' + h;
			image.setAttribute('href', url);
			lens.style.filter = `url(#${id})`;
		}
		return { host, copy, resize };
	});

	// 照片、明暗遮罩和视差共用同一个坐标系。复制层只在控件内部可见。
	let frame = 0;
	const align = () => {
		frame = 0;
		const rect = scene.getBoundingClientRect();
		const offset = reduced.matches ? 0 : Math.min(rect.height, Math.max(0, -rect.top)) * 0.16;
		const fade = Math.min(1, Math.max(0, (rect.bottom - 72) / 90));
		header.classList.toggle('over-photo', fade > 0);
		if (!fade && rect.bottom < 0) return;
		const boxes = layers.map(({ host }) => host.getBoundingClientRect());
		scene.style.setProperty('--parallax', offset + 'px');
		layers.forEach(({ host, copy }, i) => {
			const box = boxes[i];
			copy.style.width = rect.width + 'px';
			copy.style.height = rect.height + 'px';
			copy.style.left = rect.left - box.left - host.clientLeft + 'px';
			copy.style.top = rect.top - box.top - host.clientTop + 'px';
			copy.style.setProperty('--parallax', offset + 'px');
			if (host === header) copy.style.opacity = String(fade);
		});
	};
	function schedule() {
		if (!frame) frame = requestAnimationFrame(align);
	}
	const observer = new ResizeObserver(() => {
		layers.forEach(({ resize }) => resize());
		cancelAnimationFrame(frame);
		align();
	});
	observer.observe(scene);
	layers.forEach(({ host }) => observer.observe(host));
	window.addEventListener('scroll', schedule, { passive: true });
	window.addEventListener('pageshow', schedule);
	reduced.addEventListener('change', schedule);
	align();
}
