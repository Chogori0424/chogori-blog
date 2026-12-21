import { setupRefraction } from './refraction';

const reduceMotion = matchMedia('(prefers-reduced-motion: reduce)');
const links = document.querySelector<HTMLElement>('.nav-links')!;
const pill = links.querySelector<HTMLElement>('.nav-pill')!;
const current = links.querySelector<HTMLElement>('[aria-current="page"]');
const lights = Array.from(document.querySelectorAll<HTMLElement>('[data-liquid]'), (element) => ({
	element,
	x: 0,
	y: 0,
	power: 0,
}));

let pointer: { x: number; y: number } | undefined;
let touchRelease = 0;
let frame = 0;
let last = 0;
let x = 0;
let velocity = 0;
let initialized = false;

function schedule() {
	if (!frame && !reduceMotion.matches && !document.hidden) frame = requestAnimationFrame(draw);
}

function draw(now: number) {
	frame = 0;
	const dt = Math.min(0.032, (now - last) / 1000);
	last = now;
	const ease = 1 - Math.exp(-dt * 19);
	let moving = false;

	for (const light of lights) {
		const { element } = light;
		if (!pointer && !light.power) continue;
		const rect = element.getBoundingClientRect();
		if (!rect.width) {
			light.power = 0;
			element.style.removeProperty('--light');
			continue;
		}
		const px = pointer ? pointer.x - rect.left : light.x;
		const py = pointer ? pointer.y - rect.top : light.y;
		const distance = Math.hypot(Math.max(0, -px, px - rect.width), Math.max(0, -py, py - rect.height));
		const target = pointer ? Math.max(0, 1 - distance / 52) : 0;
		if (!target && !light.power) continue;
		if (!light.power) {
			light.x = px;
			light.y = py;
		}
		light.x += (px - light.x) * ease;
		light.y += (py - light.y) * ease;
		light.power += (target - light.power) * ease;
		if (Math.abs(light.power - target) < 0.005) light.power = target;
		if (light.power !== target || (target && Math.hypot(px - light.x, py - light.y) > 0.2)) moving = true;
		element.style.setProperty('--light-x', light.x.toFixed(1) + 'px');
		element.style.setProperty('--light-y', light.y.toFixed(1) + 'px');
		element.style.setProperty('--light', String(light.power));
	}

	// 只移动装饰层，保留当前页语义和原始点击区域。
	const hovered = pointer && links.querySelector<HTMLElement>('a:hover');
	const selected = links.querySelector<HTMLElement>('a:focus-visible') || hovered || current;
	if (selected && selected.offsetWidth) {
		const target = selected.offsetLeft;
		if (!initialized) x = target;
		initialized = true;
		// 固定小步长，避免低帧率时弹簧发散。
		for (let time = dt; time > 0; time -= 0.008) {
			const step = Math.min(time, 0.008);
			velocity += ((target - x) * 470 - velocity * 33) * step;
			x += velocity * step;
		}
		if (Math.abs(x - target) < 0.08 && Math.abs(velocity) < 1) {
			x = target;
			velocity = 0;
		} else moving = true;
		const stretch = Math.min(0.26, Math.abs(velocity) / 4200);
		pill.style.width = selected.offsetWidth + 'px';
		pill.style.transform = `translate3d(${x}px,0,0) scale(${1 + stretch},${1 - stretch * 0.38})`;
		links.classList.add('tracking');
	} else {
		links.classList.remove('tracking');
		initialized = false;
	}
	if (moving) schedule();
}

function clear() {
	clearTimeout(touchRelease);
	pointer = undefined;
	schedule();
}
function track(e: PointerEvent) {
	if (reduceMotion.matches) return;
	clearTimeout(touchRelease);
	pointer = { x: e.clientX, y: e.clientY };
	schedule();
}
window.addEventListener('pointermove', track, { passive: true });
window.addEventListener('pointerdown', track, { passive: true });
window.addEventListener('pointerup', (e) => {
	// 点按有时在一帧内结束，保留短暂的高光，然后自然退回。
	if (e.pointerType !== 'mouse') touchRelease = window.setTimeout(clear, 130);
});
window.addEventListener('pointercancel', clear);
document.documentElement.addEventListener('pointerleave', (e) => {
	if (e.pointerType === 'mouse') clear();
});
window.addEventListener('blur', clear);
window.addEventListener('scroll', () => {
	if (pointer) schedule();
}, { passive: true });
window.addEventListener('resize', schedule);
links.addEventListener('focusin', schedule);
links.addEventListener('focusout', schedule);
function reset() {
	cancelAnimationFrame(frame);
	frame = 0;
	initialized = false;
	velocity = 0;
	links.classList.remove('tracking');
	for (const light of lights) {
		light.power = 0;
		light.element.style.removeProperty('--light');
	}
	clear();
}
reduceMotion.addEventListener('change', reset);
document.addEventListener('visibilitychange', reset);
schedule();
setupRefraction();
