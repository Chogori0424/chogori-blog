import type { ImageMetadata } from 'astro';

// 旧文章引用了 Astro 模板自带的五张图片。仅在展示层忽略这些占位图。
export function hasCover(image?: string | ImageMetadata): image is string | ImageMetadata {
	const src = typeof image === 'string' ? image : image?.src;
	return !!src && !/(^|\/)blog-placeholder-[1-5]\./.test(src);
}
