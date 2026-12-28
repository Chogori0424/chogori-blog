import { syncAudioChart } from './audioChartTheme';
import 'photoswipe/style.css';

type Photo = { image: HTMLImageElement; src: string };
// 保留已有滚动条的槽位，避免开关预览时连带改变 vw 布局。
const root = document.documentElement;
if (root.clientWidth < window.innerWidth) root.classList.add('has-scrollbar');
const photos: Photo[] = [];
let busy = false;

async function preview(photo: Photo) {
	if (busy) return;
	busy = true;
	const group = photo.image.matches('.avatar') ? [photo] : photos.filter(p => !p.image.matches('.avatar'));
	try {
		const { default: PhotoSwipe } = await import('photoswipe');
		const dataSource = group.map(({ image, src }) => ({
			element: image, src: image.src.startsWith('blob:') ? image.src : src, msrc: image.currentSrc || image.src, alt: image.alt,
			width: Number(image.dataset.originalWidth) || image.naturalWidth || image.width || 1200,
			height: Number(image.dataset.originalHeight) || image.naturalHeight || image.height || 900,
		}));
		const viewer = new PhotoSwipe({
			dataSource, index: group.indexOf(photo), loop: false,
			closeTitle: '关闭预览', zoomTitle: '缩放', arrowPrevTitle: '上一张', arrowNextTitle: '下一张',
			errorMsg: '图片加载失败', indexIndicatorSep: ' / ', bgOpacity: 0.91,
			wheelToZoom: true, initialZoomLevel: 'fit', secondaryZoomLevel: zoom => Math.max(1, zoom.fit * 2),
			zoomAnimationDuration: 240, showAnimationDuration: 260, hideAnimationDuration: 200,
		});
		// 相邻的懒加载图片可能还没有尺寸，读取实际像素后重新适配。
		viewer.on('loadComplete', ({ content, isError }) => {
			const img = content.element;
			const item = dataSource[content.index];
			if (!isError && img instanceof HTMLImageElement) void syncAudioChart(img);
			if (isError || !(img instanceof HTMLImageElement) || !img.naturalWidth || !item) return;
			if (item.width === img.naturalWidth && item.height === img.naturalHeight) return;
			item.width = img.naturalWidth;
			item.height = img.naturalHeight;
			requestAnimationFrame(() => {
				if (viewer.isOpen && !viewer.isDestroying) viewer.refreshSlideContent(content.index);
			});
		});
		viewer.on('destroy', () => {
			document.documentElement.classList.remove('preview-open');
			busy = false;
		});
		document.documentElement.classList.add('preview-open');
		viewer.init();
	} catch {
		document.documentElement.classList.remove('preview-open');
		busy = false;
		location.assign(photo.src);
	}
}

for (const image of document.querySelectorAll<HTMLImageElement>('main img')) {
	if (image.closest('button, [aria-hidden="true"], .hero-backdrop, .lens')) continue;
	const link = image.closest('a') || image.closest('[data-route-map-viewer]')?.querySelector<HTMLAnchorElement>('a[href]');
	if (link && !/\.(avif|webp|png|jpe?g|gif|svg)$/i.test(link.pathname)) continue;
	const trigger = link || image;
	const photo = { image, src: link?.href || image.currentSrc || image.src };
	photos.push(photo);
	trigger.classList.add('photo-trigger');
	trigger.setAttribute('aria-haspopup', 'dialog');
	if (link) {
		link.removeAttribute('target');
	} else {
		trigger.tabIndex = 0;
		trigger.setAttribute('role', 'button');
		trigger.setAttribute('aria-label', '预览' + (image.alt || image.closest('article')?.querySelector('h3')?.textContent || '图片'));
		trigger.addEventListener('keydown', event => {
			if (event.key === 'Enter' || event.key === ' ') {
				event.preventDefault();
				void preview(photo);
			}
		});
	}
	trigger.addEventListener('click', event => {
		event.preventDefault();
		void preview(photo);
	});
}
