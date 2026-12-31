import { JsonLd } from './Document.js';

export const BRAND = {
  name: 'HIGHH',
  url: 'https://highh.space/',
  alternateName: 'highh.space',
  title: 'HIGHH — Coding Practice & Competitive Programming',
  description: 'HIGHH (highh.space) is a coding practice and competitive programming platform for DSA problems, contests, system design, and developer collaboration.',
  logo: 'https://highh.space/highh-logo.png',
  image: 'https://highh.space/highh-share.png',
} as const;

/** One unambiguous site identity on the canonical homepage. */
export function BrandIdentity() {
  const organization = BRAND.url + '#organization';
  const website = BRAND.url + '#website';
  const application = BRAND.url + '#application';
  return <JsonLd json={JSON.stringify({
    '@context': 'https://schema.org',
    '@graph': [
      {'@type': 'Organization', '@id': organization, name: BRAND.name, alternateName: BRAND.alternateName,
        url: BRAND.url, description: BRAND.description,
        logo: {'@type': 'ImageObject', url: BRAND.logo, width: 192, height: 192}},
      {'@type': 'WebSite', '@id': website, name: BRAND.name, alternateName: BRAND.alternateName,
        url: BRAND.url, inLanguage: 'en', publisher: {'@id': organization}},
      {'@type': 'WebApplication', '@id': application, name: BRAND.name, url: BRAND.url,
        description: BRAND.description, applicationCategory: 'EducationalApplication',
        operatingSystem: 'Web browser', image: BRAND.image, publisher: {'@id': organization}},
      {'@type': 'WebPage', '@id': BRAND.url + '#webpage', name: BRAND.title, url: BRAND.url,
        description: BRAND.description, inLanguage: 'en', isPartOf: {'@id': website},
        mainEntity: {'@id': application}, about: {'@id': organization}},
    ],
  })} />;
}
