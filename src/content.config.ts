import { defineCollection } from 'astro:content';
import { glob } from 'astro/loaders';
import { z } from 'astro/zod';

/**
 * Projects: one Markdown file per project in src/content/projects/.
 * Files starting with "_" (e.g. _template.md) are ignored.
 * The file name (without .md) becomes the URL: /projects/<file-name>/
 */
const projects = defineCollection({
  loader: glob({ base: './src/content/projects', pattern: '**/[^_]*.md' }),
  schema: ({ image }) =>
    z.object({
      title: z.string().max(90),
      /** One or two sentences, <= 160 chars. Also used as the meta description. */
      summary: z.string().max(160),
      /** "work" = built at an employer; "capstone" / "course-lab" = Ostad Mastering DevOps. */
      kind: z.enum(['work', 'capstone', 'course-lab']),
      /** Badge text, e.g. "Bitopi Group" or "Ostad Mastering DevOps · Module 13". */
      origin: z.string(),
      role: z.string(),
      period: z.string(),
      date: z.coerce.date(),
      stack: z.array(z.string()).min(1),
      highlights: z.array(z.string()).min(1).max(6),
      metrics: z.array(z.object({ value: z.string(), label: z.string() })).max(4).default([]),
      links: z
        .object({
          repo: z.url().optional(),
          gitops: z.url().optional(),
          image: z.url().optional(),
          demo: z.url().optional(),
          doc: z.url().optional(),
        })
        .default({}),
      cover: image(),
      coverAlt: z.string(),
      gallery: z
        .array(z.object({ src: image(), alt: z.string(), caption: z.string().optional() }))
        .default([]),
      featured: z.boolean().default(false),
      order: z.number().int().default(100),
      draft: z.boolean().default(false),
    }),
});

const posts = defineCollection({
  loader: glob({ base: './src/content/posts', pattern: '**/[^_]*.md' }),
  schema: ({ image }) =>
    z.object({
      title: z.string().max(110),
      description: z.string().max(170),
      pubDate: z.coerce.date(),
      updatedDate: z.coerce.date().optional(),
      tags: z.array(z.string()).default([]),
      cover: image().optional(),
      coverAlt: z.string().optional(),
      relatedProject: z.string().optional(),
      draft: z.boolean().default(false),
    }),
});

export const collections = { projects, posts };
