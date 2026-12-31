// Stable URLs use existing problem IDs. The old ?problem= link is still accepted.
export const problemTabs = Object.freeze({
    description: 'descTab', editorial: 'editorialTab', solutions: 'solutionsTab',
    discussion: 'discussionTab', submissions: 'subTab'
});
const slugPattern = /^[A-Za-z0-9_-]+$/;
export type ProblemTab = keyof typeof problemTabs;
export type DesignSection = "system-design" | "low-level-design";
const validTab = (tab: unknown): tab is ProblemTab => typeof tab === "string" && Object.hasOwn(problemTabs, tab);
export const isSlug = (value: unknown): value is string => typeof value === 'string' && slugPattern.test(value);

export function problemPath(id: string, tab: ProblemTab = 'description') {
    if (typeof id !== 'string' || !id || !validTab(tab)) throw new Error('Invalid problem route');
    if (isSlug(id)) return '/problems/' + id + '/' + tab + '/';
    // Existing administrative IDs not eligible for SEO slugs remain usable.
    return '/?' + new URLSearchParams({problem: id, ...(tab !== 'description' ? {tab} : {})});
}

export function parseProblemRoute(location: Pick<Location, "pathname" | "search">): {id: string; tab: ProblemTab} | null {
    const match = /^\/problems\/([A-Za-z0-9_-]+)\/([a-z]+)\/?$/.exec(location.pathname);
    if (match && validTab(match[2])) return {id: match[1], tab: match[2]};
    if (location.pathname !== '/' && location.pathname !== '/index.html') return null;
    const search = new URLSearchParams(location.search), id = search.get('problem');
    if (!id) return null;
    const tab = search.get('tab');
    return {id, tab: validTab(tab) ? tab : 'description'};
}

export function challengeSlug(name: string) {
    return name.toLowerCase().trim().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
}

export function designPath(section: DesignSection, id: string) {
    if (!['system-design', 'low-level-design'].includes(section) || !isSlug(id)) throw Error('Invalid design route');
    return '/' + section + '/' + id + '/';
}
/** Visiting a studio landing page must not replace its crawlable URL. */
export function isDesignLanding(pathname: string, section: DesignSection) {
    return pathname === '/' + section || pathname === '/' + section + '/';
}

export function parseDesignRoute(pathname: string, section: DesignSection) {
    if (!['system-design', 'low-level-design'].includes(section)) return null;
    const pieces = pathname.replace(/\/$/, '').split('/');
    return pieces.length === 3 && pieces[1] === section && isSlug(pieces[2]) ? pieces[2] : null;
}
export function updateLocation(path: string, mode: 'push' | 'replace' = 'push') {
    if (location.pathname + location.search + location.hash === path) return;
    window.history[mode === 'replace' ? 'replaceState' : 'pushState']({}, '', path);
}
