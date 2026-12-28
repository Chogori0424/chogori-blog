import { defineCollection } from 'astro:content';
import { glob } from 'astro/loaders';
import { z } from 'astro/zod';

const blog = defineCollection({
	// Load Markdown and MDX files in the `src/content/blog/` directory.
	loader: glob({ base: './src/content/blog', pattern: '**/*.{md,mdx}' }),
	// Type-check frontmatter using a schema
	schema: ({ image }) =>
		z.object({
			title: z.string(),
			description: z.string(),
			// 兼容已有文章和 CMS 保存的旧分类名。
			category: z.preprocess(
				(value) => value === '音频设备' ? '听音随笔' : value,
				z.enum(['家庭服务器', '网络代理', '工程制造', '听音随笔', 'AI 工具', '个人日志']),
			),
			tags: z.array(z.string()).default([]),
			// Transform string to Date object
			pinned: z.boolean().default(false),
			pubDate: z.coerce.date(),
			updatedDate: z.coerce.date().optional(),
			heroImageAlt: z.string().optional(),
			heroImage: z.preprocess(
				(value) => (value === '' ? undefined : value),
				// public 下的站内地址直接交给浏览器，只有相对路径需要 Astro 导入。
				z.union([z.string().startsWith('/'), image(), z.string().min(1)]).optional(),
			),
		}),
});

export const collections = { blog };
