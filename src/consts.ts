import hero from '../public/images/hero-k2.webp';
import mobileHero from '../public/images/hero-k2-mobile.webp';

// Global site data shared by pages, layouts, RSS, and category views.

export const SITE_TITLE = 'Chogori Blog';
export const SITE_DESCRIPTION = 'Chogori Lee 的个人技术博客';
export const SITE_TAGLINE = '把零散的折腾，整理成能长期复用的资料。';
export const SITE_URL = 'https://www.chogori.xyz';
export const AUTHOR_NAME = 'Chogori Lee';
export const AUTHOR_ROLE = '模具注塑工艺工程师';
export const AUTHOR_AVATAR = '/images/avatar.png';
// 分享卡片继续使用位图，兼容不解析 SVG 的客户端。
export const SITE_IMAGE = '/images/avatar.webp';
// 以带内容哈希的地址加载背景，原有公开链接继续有效。留空时使用内置插画。
export const HERO_IMAGE = hero.src;
export const HERO_IMAGE_MOBILE = mobileHero.src;

/**
 * 分类定义。
 * - icon：对应 CategoryIcon.astro 里的图标名。
 * - gradient：分类图标、封面占位和标签使用的两段渐变色（浅色起点、深色终点）。
 */
export const BLOG_CATEGORIES = [
	{
		name: '家庭服务器',
		slug: 'home-server',
		description: 'SV7、Docker、媒体库自动化和远程访问的部署记录。',
		icon: 'server',
		gradient: ['#5ac8fa', '#0a84ff'],
	},
	{
		name: '网络代理',
		slug: 'network-proxy',
		description: 'Surge、Quantumult X、代理规则维护与网络调试记录。',
		icon: 'globe',
		gradient: ['#64d2ff', '#30b0c7'],
	},
	{
		name: '工程制造',
		slug: 'engineering-manufacturing',
		description: 'Siemens NX/UG、模具工艺、制造现场与工程经验沉淀。',
		icon: 'gear',
		gradient: ['#ffb340', '#ff8a00'],
	},
	{
		name: '听音随笔',
		slug: 'audio-gear',
		description: '聊聊耳机和播放器，比较不同版本的音源，记下自己的听感。',
		icon: 'headphones',
		gradient: ['#ff6482', '#ff2d55'],
	},
	{
		name: 'AI 工具',
		slug: 'ai-tools',
		description: 'NotebookLM、AI 编程、智能体学习和个人知识工作流。',
		icon: 'sparkle',
		gradient: ['#bf5af2', '#7d4df0'],
	},
	{
		name: '个人日志',
		slug: 'personal-log',
		description: '技术折腾、写作复盘、旅行和长期输出计划。',
		icon: 'notebook',
		gradient: ['#30d158', '#248a3d'],
	},
] as const;

export type BlogCategory = (typeof BLOG_CATEGORIES)[number];
export type BlogCategoryName = BlogCategory['name'];

export function getCategoryByName(name: string) {
	return BLOG_CATEGORIES.find((category) => category.name === name);
}

/** 中文按每分钟约 400 字估算阅读时长，至少 1 分钟。 */
export function getReadingStats(body = '') {
	const text = body
		.replace(/!?\[([^\]]*)\]\([^)]+\)/g, '$1')
		.replace(/```[\s\S]*?```/g, ' ')
		.replace(/<[^>]+>/g, ' ')
		.replace(/[#>*_`\[\]()!-]/g, ' ');
	const cjk = (text.match(/[一-鿿]/g) ?? []).length;
	const words = (text.replace(/[一-鿿]/g, ' ').match(/[A-Za-z0-9]+/g) ?? []).length;
	return { wordCount: cjk + words, readingMinutes: Math.max(1, Math.round(cjk / 400 + words / 200)) };
}

export function getReadingMinutes(body = '') {
	return getReadingStats(body).readingMinutes;
}
