# Joyanta Sarker Joy · portfolio

Source of **[portfolio.tourwithjoy.com](https://portfolio.tourwithjoy.com/)**, the portfolio of Joyanta Sarker Joy, DevOps Engineer.

Static site built with [Astro](https://astro.build) and Tailwind CSS 4, deployed to GitHub Pages by GitHub Actions. There is no server, no database, no tracking and no third-party requests. Every page is plain HTML with about 1 KB of JavaScript for the theme toggle, mobile menu and copy-email button.

## Run it locally

Requires Node.js 22.23 or newer (CI uses Node 24).

```sh
npm ci
npm run dev        # http://localhost:4321, reloads on save
npm run build      # writes the site to dist/
npm run preview    # serves dist/ exactly as GitHub Pages will
npx astro check    # type and content checks
```

## Where things live

| Path | What it is |
|---|---|
| `src/data/site.ts` | Name, job title, email, social links, SEO defaults and search-engine verification tokens |
| `src/data/experience.ts` | Jobs, education, training and languages (used by the home page, About and CV) |
| `src/data/skills.ts`, `src/data/publications.ts` | Skill groups, research paper and study guides |
| `src/content/projects/*.md` | One file per project page |
| `src/content/posts/*.md` | One file per article |
| `src/assets/` | Images that Astro optimizes (headshot, project diagrams) |
| `public/` | Files served as they are: CV PDF, icons, social preview images |
| `scripts/` | Asset pipeline (Python + Pillow) and the pre-push secrets scan |

## Add a project

1. Copy `src/content/projects/_template.md` to `src/content/projects/<short-id>.md`. The file name becomes the URL: `/projects/<short-id>/`.
2. Put the cover image (PNG or JPG, at least 1600 px wide) in `src/assets/projects/<short-id>/` and point `cover:` at it.
3. Fill in the frontmatter. `summary` is also the Google description, so keep it under 160 characters. `kind` is `work`, `capstone` or `course-lab`; `origin` says where it came from.
4. Write the body in Markdown, starting at `##` headings.
5. Generate its social preview card: `python -I scripts/og_cards.py` (needs Python 3 with Pillow and `npm ci` done first).
6. Run `npm run build` and check the page with `npm run preview`.

## Add an article

Same steps in `src/content/posts/`: `title`, `description` (under 170 characters), `pubDate`, `tags`, optional `cover` and `relatedProject` (the id of a project). Set `draft: true` to keep a file out of the site.

## Before every push

```powershell
pwsh scripts/check-secrets.ps1
```

It scans everything git would commit, plus `dist/`, for cloud keys, tokens, private keys, hard-coded passwords, real IP addresses, load balancer and dynamic DNS hostnames, and phone numbers. The same scan runs in CI and blocks the deploy if it finds anything. Screenshots and diagrams cannot be scanned, so look at every new image before you add it.

## Deploy

Pushing to `main` runs `.github/workflows/deploy.yml`: secrets scan, `astro check`, build, then deploy to GitHub Pages. It takes about two minutes.

## Custom domain

The site is served at `portfolio.tourwithjoy.com` (GitHub also redirects `jsjoybitopibd.github.io` there).

- DNS (Namecheap → Advanced DNS): `CNAME` record, host `portfolio`, value `jsjoybitopibd.github.io.`
- GitHub: Settings → Pages → Custom domain = `portfolio.tourwithjoy.com`, **Enforce HTTPS** on.
- In this repo the domain appears in `public/CNAME`, `site` in `astro.config.mjs` and `SITE_LABEL` in `scripts/og_cards.py`.

To move to another domain later, change those three places, re-run `python -I scripts/og_cards.py`, update the DNS and the Pages setting, and push. GitHub Pages cannot redirect from an old custom domain, so the old address stops working: pick a long-term domain.

## Search engines

- Google Search Console → add the site → HTML tag method → paste the `content` value into `googleSiteVerification` in `src/data/site.ts` → push → Verify → Sitemaps → submit `sitemap-index.xml`.
- Bing Webmaster Tools → import from Search Console (or paste the token into `bingSiteVerification`).

## Credits

Some project pages describe apps forked from public course repositories by roy35-909; the infrastructure, pipelines, diagrams and write-ups are my own. Fonts: Plus Jakarta Sans and JetBrains Mono (SIL Open Font License).
