const fmt = new Intl.DateTimeFormat('en-GB', { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' });

export const formatDate = (d: Date) => fmt.format(d);

/** Rough reading time from Markdown source. */
export function readingTime(body: string | undefined): string {
  const words = (body ?? '').replace(/```[\s\S]*?```/g, ' ').split(/\s+/).filter(Boolean).length;
  return `${Math.max(1, Math.round(words / 220))} min read`;
}

export const KIND_LABEL: Record<string, string> = {
  work: 'Work',
  capstone: 'Capstone',
  'course-lab': 'Course lab',
};
