# Joyanta Sarker Joy · portfolio

Source of **[jsjoybitopibd.github.io](https://jsjoybitopibd.github.io/)**, the portfolio of Joyanta Sarker Joy, DevOps Engineer.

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

## Move to a custom domain

1. Buy the domain, then add DNS records at the registrar:
   - apex `A` records: `185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153`
   - apex `AAAA` records: `2606:50c0:8000::153`, `2606:50c0:8001::153`, `2606:50c0:8002::153`, `2606:50c0:8003::153`
   - `www` `CNAME` to `jsjoybitopibd.github.io`
2. GitHub: Settings → Pages → Custom domain → enter the domain, wait for the DNS check, then tick **Enforce HTTPS**.
3. In this repo: add `public/CNAME` containing just the domain, change `site` in `astro.config.mjs`, and change `SITE_LABEL` in `scripts/og_cards.py` (then re-run it). Push.
4. In Google Search Console, add the new domain and submit `https://<domain>/sitemap-index.xml`.

## Search engines

- Google Search Console → add the site → HTML tag method → paste the `content` value into `googleSiteVerification` in `src/data/site.ts` → push → Verify → Sitemaps → submit `sitemap-index.xml`.
- Bing Webmaster Tools → import from Search Console (or paste the token into `bingSiteVerification`).

## Credits

Some project pages describe apps forked from public course repositories by roy35-909; the infrastructure, pipelines, diagrams and write-ups are my own. Fonts: Plus Jakarta Sans and JetBrains Mono (SIL Open Font License).
