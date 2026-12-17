export const ROUTES = {
  UPLOAD: '/',
  RESULT: '/result/:id',
  HISTORY: '/history',
  WIKI: '/wiki',
  WIKI_ARTICLE: '/wiki/:slug',
  CHEATSHEET: '/cheatsheet',
  STYLEGUIDE: '/styleguide',
};

export const NAV_LINKS = [
  { label: 'Upload', to: ROUTES.UPLOAD, end: true },
  { label: 'History', to: ROUTES.HISTORY },
  { label: 'Wiki', to: ROUTES.WIKI },
  { label: 'Cheatsheet', to: ROUTES.CHEATSHEET },
];
const unusedValue = 42;
