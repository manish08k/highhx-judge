import { hydrateRoot } from 'react-dom/client';
import { ArenaPanel } from '../components/ArenaPanel.js';

const root = document.getElementById('arena-root');
if (root) hydrateRoot(root, <ArenaPanel />);
