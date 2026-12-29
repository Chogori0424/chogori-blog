import { readFileSync } from 'node:fs';
import type { APIRoute } from 'astro';

// 原图保留系统配色，正文和放大预览使用同一份数据生成的固定配色。
const timeline = readFileSync('public/uploads/baidu-pan-splash/timing.svg', 'utf8');
const darkQuery = '@media (prefers-color-scheme: dark)';
if (!timeline.includes(darkQuery)) throw new Error('冷启动时间线缺少深色样式');

export function getStaticPaths() {
	return ['light', 'dark'].map(theme => ({ params: { theme } }));
}

export const GET: APIRoute = ({ params }) => {
	const media = params.theme === 'dark' ? '@media all' : '@media not all';
	return new Response(timeline.replaceAll(darkQuery, media), {
		headers: { 'Content-Type': 'image/svg+xml; charset=utf-8' },
	});
};
