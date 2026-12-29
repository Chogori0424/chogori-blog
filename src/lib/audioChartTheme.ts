// SVG 作为外链图片时，部分浏览器仍按系统主题绘制。为每张已加载的图
// 保留两个稳定地址，避免切换时撤销仍在解码的图片。页面卸载时浏览器释放它们。
const root = document.documentElement;
const chart = /^\/(uploads\/navidrome-music-library-|uploads\/cd-qq-apple-lossless\/charts\/|uploads\/(?:mac-144hz|abx-128|baidu-pan-splash)\/|_astro\/(?:cd-qq-apple-lossless|mac-144hz|abx-128)\.)[^/]+\.svg$/;
const sources = new Map<string, string>();
const variants = new Map<string, Promise<{ light: string; dark: string }>>();

async function prepare(src: string) {
	const response = await fetch(src, { cache: 'force-cache' });
	if (!response.ok) throw new Error('无法读取图表');
	const svg = await response.text();
	// 只替换样式区，两个主题共享后面的频谱和封面数据。
	const split = svg.lastIndexOf('</style>') + '</style>'.length;
	const body = new Blob([svg.slice(split)]);
	const make = (media: string) => {
		const head = svg.slice(0, split).replaceAll('@media (prefers-color-scheme: dark)', '@media ' + media);
		const url = URL.createObjectURL(new Blob([head, body], { type: 'image/svg+xml' }));
		sources.set(url, src);
		return url;
	};
	return { light: make('not all'), dark: make('all') };
}

export async function syncAudioChart(image: HTMLImageElement) {
	const src = sources.get(image.src) || image.src;
	if (!src) return;
	const url = new URL(src);
	if (url.origin !== location.origin || !chart.test(url.pathname)) return;
	if (!variants.has(src)) variants.set(src, prepare(src));
	try {
		const pair = await variants.get(src);
		// 等待期间可能已经多次切换主题，或预览已翻到另一张图。
		if (!pair || (sources.get(image.src) || image.src) !== src) return;
		const next = root.dataset.theme === 'dark' ? pair.dark : pair.light;
		if (image.src !== next) image.src = next;
	} catch {
		// 保留原始 SVG，下次切换时重试。
		variants.delete(src);
	}
}

const images = [...document.images].filter(img => img.src && chart.test(new URL(img.src).pathname));
if (images.length) {
	const refresh = () => {
		for (const img of images) {
			if (img.complete || sources.has(img.src) || variants.has(img.src)) void syncAudioChart(img);
		}
		document.querySelectorAll<HTMLImageElement>('.pswp img').forEach(syncAudioChart);
	};
	for (const img of images) img.addEventListener('load', () => void syncAudioChart(img));
	new MutationObserver(refresh).observe(root, { attributes: true, attributeFilter: ['data-theme'] });
	refresh();
}
