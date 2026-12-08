/**
 * Single source of truth for identity, links and SEO defaults.
 * The public site URL lives in astro.config.mjs (`site`) — change it there
 * (and add public/CNAME) when the custom domain goes live.
 */
export const SITE = {
  name: 'Joyanta Sarker Joy',
  givenName: 'Joyanta',
  familyName: 'Sarker',
  alternateName: ['Joyanta Sarker', 'Joy Sarker'],
  jobTitle: 'DevOps Engineer',
  /** Home page <title>. Other pages use "<page> · Joyanta Sarker Joy". */
  homeTitle: 'Joyanta Sarker Joy – DevOps Engineer · AWS, Terraform, Kubernetes',
  description:
    'Joyanta Sarker Joy is a DevOps Engineer at Bitopi Group in Dhaka, Bangladesh, building AWS infrastructure, Terraform, Docker, Kubernetes and GitOps CI/CD pipelines.',
  tagline:
    'I build cloud infrastructure that ships itself: AWS, Terraform, Docker, Kubernetes and GitOps pipelines, with the monitoring to prove they work.',
  location: { locality: 'Dhaka', country: 'BD', label: 'Dhaka, Bangladesh' },
  email: 'joyanta.research@gmail.com',
  employer: { name: 'Bitopi Group', description: 'Ready-made garment group with 10,000+ employees' },
  alumniOf: { name: 'Daffodil International University', url: 'https://daffodilvarsity.edu.bd/' },
  image: '/images/joyanta-sarker-joy.jpg',
  ogImage: '/og/default.jpg',
  ogImageAlt: 'Joyanta Sarker Joy, DevOps Engineer: AWS, Terraform, Docker, Kubernetes, GitHub Actions, Argo CD',
  cvPdf: '/cv/Joyanta_Sarker_Joy_DevOps_Engineer_CV.pdf',
  locale: 'en_US',
  /** Paste the token from Google Search Console (HTML tag method) here, then redeploy. */
  googleSiteVerification: '',
  /** Paste the token from Bing Webmaster Tools (meta tag method) here, then redeploy. */
  bingSiteVerification: '',
  socials: {
    linkedin: 'https://www.linkedin.com/in/joyanta-sarker-joy-537049282',
    github: 'https://github.com/JsJoyBitopibd',
    dockerhub: 'https://hub.docker.com/u/joyantasarkerjoy',
  },
  /** Public repository of this website (shown in the footer as proof of the pipeline). */
  sourceRepo: 'https://github.com/JsJoyBitopibd/JsJoyBitopibd.github.io',
  knowsAbout: [
    'DevOps',
    'Amazon Web Services',
    'Terraform',
    'Docker',
    'Kubernetes',
    'GitHub Actions',
    'Argo CD',
    'GitOps',
    'CI/CD',
    'SonarQube',
    'Prometheus',
    'Grafana',
    'Loki',
    'Zabbix',
    'Jenkins',
    'Ansible',
    'Linux',
    'Nginx',
    'Python',
    '.NET Core',
    'Next.js',
    'Flutter',
    'SQL Server',
    'Retrieval-augmented generation',
  ],
} as const;

export const NAV = [
  { href: '/projects/', label: 'Projects' },
  { href: '/blog/', label: 'Writing' },
  { href: '/about/', label: 'About' },
  { href: '/cv/', label: 'CV' },
] as const;
