// WebKit 的外链 SVG 可能始终跟随系统主题。只在站点配色与系统不同时
// 覆盖图内媒体查询，保留原始频谱、下载链接和图片懒加载。
const chart = 'img[src^="/uploads/cd-qq-apple-lossless/charts/"], img[src^="/_astro/cd-qq-apple-lossless."]';
const system = matchMedia('(prefers-color-scheme: dark)');
const root = document.documentElement;
const overrides = new Map<string, Promise<string>>();
const original = new WeakMap<HTMLImageElement, string>();

function needsOverride() {
	return (root.dataset.theme === 'dark') !== system.matches;
}

const webkit = navigator.vendor.startsWith('Apple');

export async function syncAudioChart(image: HTMLImageElement) {
	if (!webkit) return;
	const src = original.get(image) || image.src;
	const url = new URL(src);
	if (url.origin !== location.origin || !/^\/(uploads\/cd-qq-apple-lossless\/charts\/|_astro\/cd-qq-apple-lossless\.)[^/]+\.svg$/.test(url.pathname)) return;
	original.set(image, src);
	if (!needsOverride()) {
		if (image.src !== src) image.src = src;
		return;
	}
	if (!overrides.has(src)) {
		const media = root.dataset.theme === 'dark' ? 'all' : 'not all';
		overrides.set(src, fetch(src, { cache: 'force-cache' }).then(async response => {
			if (!response.ok) throw new Error('无法读取图表');
			const svg = (await response.text()).replaceAll('@media (prefers-color-scheme: dark)', '@media ' + media);
			return URL.createObjectURL(new Blob([svg], { type: 'image/svg+xml' }));
		}).catch(() => {
			overrides.delete(src);
			return src;
		}));
	}
	const pending = overrides.get(src);
	const result = await pending;
	if (result && pending === overrides.get(src) && image.src !== result) image.src = result;
}

if (webkit && document.querySelector(chart)) {
	const images = [...document.querySelectorAll<HTMLImageElement>(chart)];
	const refresh = () => {
		for (const url of overrides.values()) void url.then(value => URL.revokeObjectURL(value));
		overrides.clear();
		for (const img of images) if (img.complete) void syncAudioChart(img);
		document.querySelectorAll<HTMLImageElement>('.pswp img').forEach(syncAudioChart);
	};
	document.addEventListener('load', event => {
		const img = event.target;
		if (img instanceof HTMLImageElement && (img.matches(chart) || img.closest('.pswp'))) void syncAudioChart(img);
	}, true);
	new MutationObserver(refresh).observe(root, { attributes: true, attributeFilter: ['data-theme'] });
	system.addEventListener('change', refresh);
	refresh();
}
