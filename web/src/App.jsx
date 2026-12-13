import { useEffect, useState } from 'react';
import { LAST } from './model/model.js';
import { TreeScreen, MetricsScreen, PageScreen, DriversScreen, AgendaScreen, pageFromRoute } from './screens.jsx';

const PHONE = '(max-width: 760px)';

function useHash() {
  const [hash, setHash] = useState(window.location.hash);
  useEffect(() => {
    const on = () => { setHash(window.location.hash); window.scrollTo(0, 0); };
    window.addEventListener('hashchange', on);
    return () => window.removeEventListener('hashchange', on);
  }, []);
  return hash;
}

function usePhone() {
  const [phone, setPhone] = useState(() => window.matchMedia(PHONE).matches);
  useEffect(() => {
    const m = window.matchMedia(PHONE), on = () => setPhone(m.matches);
    m.addEventListener('change', on);
    return () => m.removeEventListener('change', on);
  }, []);
  return phone;
}

const TITLES = { tree: 'Tree', metrics: 'Metrics', drivers: 'Drivers', agenda: 'Learning agenda', metric: 'Metric', driver: 'Driver' };

export default function App() {
  const hash = useHash(), phone = usePhone();
  const [si, setStep] = useState(LAST);
  const parts = hash.replace(/^#\/?/, '').split('/').map((p) => decodeURIComponent(p));
  const kind = parts[0] || 'tree';
  useEffect(() => { document.title = 'Insight Factory · ' + (TITLES[kind] || 'Tree'); }, [kind]);
  const props = { phone, si, setStep, key: kind + (phone ? ':phone' : ':desktop') };
  if (kind === 'metrics') return <MetricsScreen {...props} />;
  if (kind === 'drivers') return <DriversScreen {...props} />;
  if (kind === 'agenda') return <AgendaScreen {...props} />;
  if (kind === 'metric' || kind === 'driver') {
    const page = pageFromRoute(kind, parts[1]);
    if (page) return <PageScreen {...props} page={page} />;
  }
  return <TreeScreen {...props} />;
}
