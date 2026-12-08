import { SITE } from '../data/site';
import { EDUCATION } from '../data/experience';

/** Absolute URL helper: abs(site, '/about/') -> https://example.com/about/ */
export const abs = (site: URL, path: string) => new URL(path, site).href;

export const personId = (site: URL) => abs(site, '/#person');
export const websiteId = (site: URL) => abs(site, '/#website');

export function person(site: URL) {
  return {
    '@type': 'Person',
    '@id': personId(site),
    name: SITE.name,
    givenName: SITE.givenName,
    familyName: SITE.familyName,
    alternateName: [...SITE.alternateName],
    jobTitle: SITE.jobTitle,
    description: SITE.description,
    url: abs(site, '/'),
    image: abs(site, SITE.image),
    email: `mailto:${SITE.email}`,
    address: {
      '@type': 'PostalAddress',
      addressLocality: SITE.location.locality,
      addressCountry: SITE.location.country,
    },
    worksFor: {
      '@type': 'Organization',
      name: SITE.employer.name,
      description: SITE.employer.description,
      address: { '@type': 'PostalAddress', addressLocality: 'Dhaka', addressCountry: 'BD' },
    },
    alumniOf: {
      '@type': 'CollegeOrUniversity',
      name: SITE.alumniOf.name,
      sameAs: SITE.alumniOf.url,
    },
    hasCredential: {
      '@type': 'EducationalOccupationalCredential',
      credentialCategory: 'degree',
      name: EDUCATION[0].degree,
      recognizedBy: { '@type': 'CollegeOrUniversity', name: SITE.alumniOf.name },
    },
    knowsAbout: [...SITE.knowsAbout],
    knowsLanguage: ['bn', 'en', 'hi', 'de'],
    sameAs: Object.values(SITE.socials),
  };
}

export function website(site: URL) {
  return {
    '@type': 'WebSite',
    '@id': websiteId(site),
    url: abs(site, '/'),
    name: SITE.name,
    description: SITE.description,
    inLanguage: 'en',
    publisher: { '@id': personId(site) },
    author: { '@id': personId(site) },
  };
}

export function profilePage(site: URL, path: string) {
  return {
    '@type': 'ProfilePage',
    '@id': abs(site, path) + '#profile',
    url: abs(site, path),
    name: `About ${SITE.name}`,
    isPartOf: { '@id': websiteId(site) },
    mainEntity: { '@id': personId(site) },
    dateModified: new Date().toISOString(),
  };
}

export function breadcrumbs(site: URL, items: { name: string; path: string }[]) {
  return {
    '@type': 'BreadcrumbList',
    itemListElement: items.map((it, i) => ({
      '@type': 'ListItem',
      position: i + 1,
      name: it.name,
      item: abs(site, it.path),
    })),
  };
}

export function blogPosting(
  site: URL,
  p: { path: string; title: string; description: string; published: Date; modified?: Date; image: string; tags: string[] },
) {
  return {
    '@type': 'BlogPosting',
    '@id': abs(site, p.path) + '#article',
    headline: p.title,
    description: p.description,
    url: abs(site, p.path),
    mainEntityOfPage: abs(site, p.path),
    datePublished: p.published.toISOString(),
    dateModified: (p.modified ?? p.published).toISOString(),
    image: p.image,
    keywords: p.tags.join(', '),
    inLanguage: 'en',
    author: { '@id': personId(site) },
    publisher: { '@id': personId(site) },
    isPartOf: { '@id': websiteId(site) },
  };
}

export function projectWork(
  site: URL,
  p: { path: string; title: string; summary: string; date: Date; image: string; stack: string[]; repo?: string },
) {
  const base = {
    '@id': abs(site, p.path) + '#work',
    name: p.title,
    description: p.summary,
    url: abs(site, p.path),
    image: p.image,
    dateCreated: p.date.toISOString().slice(0, 10),
    keywords: p.stack.join(', '),
    author: { '@id': personId(site) },
    creator: { '@id': personId(site) },
    inLanguage: 'en',
  };
  return p.repo
    ? { '@type': 'SoftwareSourceCode', ...base, codeRepository: p.repo }
    : { '@type': 'CreativeWork', ...base };
}

export function itemList(site: URL, name: string, path: string, items: { name: string; path: string }[]) {
  return {
    '@type': 'CollectionPage',
    '@id': abs(site, path),
    url: abs(site, path),
    name,
    isPartOf: { '@id': websiteId(site) },
    about: { '@id': personId(site) },
    mainEntity: {
      '@type': 'ItemList',
      itemListElement: items.map((it, i) => ({ '@type': 'ListItem', position: i + 1, url: abs(site, it.path), name: it.name })),
    },
  };
}
