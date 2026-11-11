import { StrictMode, useCallback, useEffect, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import cytoscape from 'cytoscape';
import './style.css';

type Skill = { id: string; label: string; projects?: number };
type Project = { id: string; label: string; description: string; skills: Skill[]; startDate: string; endDate: string; company: string | null; repository: string; sources: string[]; sourceCommit: string; repositoryCreatedAt: string; projectKind: string; projectStatus: string; isDemo: boolean; scopeNote: string };
type Network = { nodes: { id: string; label: string; kind: string }[]; edges: { id: string; source: string; target: string }[] };
function sourceUrl(value: string): string | null {
  try {
    const url = new URL(value);
    return url.protocol === 'https:' && url.hostname === 'github.com' && !url.username && !url.password ? url.href : null;
  } catch { return null; }
}
function projectStatus(project: Project): string {
  return project.projectStatus === 'completed' ? 'Terminé' : project.projectStatus === 'in-progress' ? 'En cours' : 'Statut non renseigné';
}
function trapDialogFocus(event: React.KeyboardEvent<HTMLDialogElement>) {
  if (event.key !== 'Tab') return;
  const items = [...event.currentTarget.querySelectorAll<HTMLElement>('button:not([disabled]), a[href]')];
  const first = items[0], last = items[items.length - 1];
  if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last?.focus(); }
  else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first?.focus(); }
}
async function get<T,>(path: string, signal: AbortSignal): Promise<T> {
  const response = await fetch(path, { signal });
  if (!response.ok) throw new Error('Le service est temporairement indisponible.');
  return response.json();
}
function Graph({ network, onSelect }: { network: Network; onSelect: (id: string) => void }) {
  const container = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const graph = cytoscape({
      container: container.current,
      elements: [...network.nodes.map(data => ({ data })), ...network.edges.map(data => ({ data }))],
      style: [
        { selector: 'node', style: { label: 'data(label)', 'font-size': 12, 'text-wrap': 'wrap', 'text-max-width': '110px', color: '#dce9e3', 'text-valign': 'bottom', 'text-margin-y': 12, 'background-color': '#88b8a1', width: 22, height: 22 } },
        { selector: 'node[kind="project"]', style: { 'background-color': '#d8e4b4', width: 42, height: 42, 'border-width': 8, 'border-color': '#d8e4b4', 'border-opacity': 0.1 } },
        { selector: 'edge', style: { width: 1, 'line-color': '#6b8a7b', opacity: 0.5, 'curve-style': 'bezier' } },
        { selector: ':selected', style: { 'border-width': 4, 'border-color': '#ffffff', 'border-opacity': 1 } },
      ],
      layout: { name: 'cose', animate: false, padding: 45, nodeRepulsion: () => 9500, idealEdgeLength: () => 100 },
      minZoom: 0.35, maxZoom: 2.5,
    });
    graph.on('tap', 'node', event => onSelect(event.target.id()));
    const resize = new ResizeObserver(() => { graph.resize(); graph.fit(undefined, 45); });
    if (container.current) resize.observe(container.current);
    return () => { resize.disconnect(); graph.destroy(); };
  }, [network, onSelect]);
  return <div ref={container} className="graph-canvas" role="img" aria-label="Graphe interactif des projets et competences. Les memes informations sont accessibles dans les cartes de projets." />;
}
const emptyNetwork: Network = { nodes: [], edges: [] };
function App() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [skills, setSkills] = useState<Skill[]>([]);
  const [network, setNetwork] = useState<Network>(emptyNetwork);
  const [skill, setSkill] = useState('');
  const [selected, setSelected] = useState<string | null>(null);
  const [status, setStatus] = useState<'loading' | 'ready' | 'error'>('loading');
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    setStatus('loading');
    Promise.all([
      get<Project[]>('/api/projects', controller.signal),
      get<Skill[]>('/api/skills', controller.signal),
      get<Network>('/api/graph', controller.signal),
    ]).then(([p, s, g]) => { setProjects(p); setSkills(s); setNetwork(g); setStatus('ready'); })
      .catch(error => { if (error.name !== 'AbortError') setStatus('error'); });
    return () => controller.abort();
  }, [attempt]);
  const filtered = projects.filter(project => !skill || project.skills.some(item => item.id === skill));
  const ids = new Set(filtered.flatMap(project => [project.id, ...project.skills.map(item => item.id)]));
  // Preserve the network object between ordinary selection changes to keep the layout stable.
  const displayed = useRef<{ skill: string; source: Network; value: Network } | null>(null);
  if (!displayed.current || displayed.current.skill !== skill || displayed.current.source !== network) {
    displayed.current = { skill, source: network, value: { nodes: network.nodes.filter(n => ids.has(n.id)), edges: network.edges.filter(e => filtered.some(p => p.id === e.source)) } };
  }
  const selectNode = useCallback((id: string) => {
    if (skills.some(item => item.id === id)) { setSkill(id); setSelected(null); }
    else setSelected(id);
  }, [skills]);
  const detail = projects.find(project => project.id === selected);
  const allDemo = projects.length > 0 && projects.every(project => project.isDemo);
  const allSourced = projects.length > 0 && projects.every(project => !project.isDemo && sourceUrl(project.repository));
  return <>
    <header className="site-header"><a className="brand" href="#"><span className="brand-mark">s</span> semantic<span className="brand-dot">.</span></a><nav aria-label="Navigation principale"><a href="#projects">Projets</a><a href="#knowledge">Graphe de connaissances ↗</a></nav><span className="edition">PORTFOLIO / 01</span></header>
    <main>
      <section className="hero"><div className="eyebrow"><span className="live-dot" /> EXPLORER LES CONNEXIONS</div><div className="hero-row"><h1>Les compétences<br />prennent <em>du sens.</em></h1><div className="hero-aside"><p>Chaque projet raconte une histoire.<br />Leurs connexions révèlent un parcours.</p><a className="text-link" href="#knowledge">Explorer le graphe <span>↓</span></a></div></div><div className="demo-note"><span>{allDemo ? 'ESPACE DE DÉMONSTRATION' : allSourced ? 'PROJETS GITHUB' : 'PORTFOLIO'}</span> {allDemo ? 'Les projets et expériences présentés ici sont fictifs.' : allSourced ? 'Projets issus des dépôts publics de delphin28. Retrouvez les sources sur chaque fiche.' : 'Les projets publiés apparaissent ici. Les exemples fictifs sont signalés sur leurs fiches.'}</div></section>
      <section id="knowledge" className="knowledge"><div className="section-head"><div><span className="eyebrow">01 / VUE D’ENSEMBLE</span><h2>Un parcours connecté</h2></div><span className="subtle">Des projets. Des compétences. Des liens.</span></div>
        <div className="explorer"><aside className="filter-panel"><label htmlFor="skill">Filtrer par compétence</label><select id="skill" value={skill} onChange={event => { setSkill(event.target.value); setSelected(null); }}><option value="">Toutes les compétences</option>{skills.map(item => <option key={item.id} value={item.id}>{item.label}</option>)}</select><p>Chaque lien associe un projet à une compétence mise en pratique.</p><div className="legend"><span><i className="project-dot" /> Projet</span><span><i className="skill-dot" /> Compétence</span></div><div className="metrics"><div><strong>{status === 'ready' ? filtered.length.toString().padStart(2, '0') : '—'}</strong><span>projets visibles</span></div><div><strong>{status === 'ready' ? skills.length.toString().padStart(2, '0') : '—'}</strong><span>compétences au total</span></div></div></aside><div className="graph-panel">{status === 'ready' && displayed.current.value.nodes.length > 0 && <Graph network={displayed.current.value} onSelect={selectNode} />}{status === 'ready' && displayed.current.value.nodes.length === 0 && <div className="graph-state" role="status">Aucun projet publié pour le moment.</div>}{status === 'loading' && <div className="graph-state" role="status">Chargement du graphe…</div>}{status === 'error' && <div className="graph-state" role="alert"><p>Impossible de charger le portfolio.</p><button onClick={() => setAttempt(attempt + 1)}>Réessayer</button></div>}<div className="graph-caption">{status === 'ready' ? 'Sélectionnez un projet pour découvrir son histoire' : 'SEMANTIC / KNOWLEDGE GRAPH'}<span>RDF · SPARQL</span></div></div></div>
      </section>
      <section id="projects" className="projects-section"><div className="section-head"><div><span className="eyebrow">02 / EN PRATIQUE</span><h2>Les projets, en détail</h2></div><span className="subtle">{status === 'ready' ? `${filtered.length} projets à découvrir` : 'Chargement…'}</span></div>
        {status === 'ready' && !filtered.length && <p role="status">{skill ? 'Aucun projet pour cette compétence.' : 'Aucun projet publié pour le moment.'}</p>}
        <div className="cards">{status === 'ready' && filtered.map((project, index) => <article className={`project-card ${selected === project.id ? 'selected' : ''}`} key={project.id}><div className="card-top"><span>{project.isDemo ? 'DÉMONSTRATION' : project.projectKind === 'learning' ? 'TUTORIEL / TP' : `PROJET / ${String(index + 1).padStart(2, '0')}`}</span><span>{projectStatus(project)} <i className={project.projectStatus === 'in-progress' ? 'live-dot' : 'done'} /></span></div><h3>{project.label}</h3><p>{project.description}</p><div className="tags">{project.skills.map(item => <button key={item.id} onClick={() => { setSkill(item.id); setSelected(null); }} aria-label={`Filtrer par ${item.label}`}>{item.label}</button>)}</div><div className="card-bottom"><span>{project.startDate ? project.startDate.slice(0, 4) : 'Dates non renseignées'}{project.endDate && project.endDate.slice(0, 4) !== project.startDate.slice(0, 4) ? ` — ${project.endDate.slice(0, 4)}` : ''}</span><button onClick={() => setSelected(project.id)}>Voir le projet ↗</button></div></article>)}</div>
      </section>
      <section className="principles"><span className="eyebrow">CONÇU AUTOUR DE LA CONFIANCE</span><h2>Des données structurées.<br />Des liens vérifiables.</h2><p>Ce portfolio s’appuie sur un graphe de connaissances. Les données sont contrôlées par des règles de validation avant leur publication.</p><span className="tech-label">RDF / SHACL / SPARQL</span></section>
    </main><footer><a className="brand" href="#">semantic.</a><span>Un portfolio qui fait le lien.</span><span>VERSION 0.2.1 · {allDemo ? 'DÉMONSTRATION' : 'PORTFOLIO'}</span></footer>
    {detail && <div className="modal-backdrop" onClick={() => setSelected(null)}><dialog open aria-modal="true" aria-labelledby="project-title" onClick={event => event.stopPropagation()} onKeyDown={event => { if (event.key === 'Escape') setSelected(null); trapDialogFocus(event); }} ref={element => { if (element) element.querySelector<HTMLButtonElement>('button')?.focus(); }}><button className="close" aria-label="Fermer" onClick={() => setSelected(null)}>×</button><span className="eyebrow">{detail.isDemo ? 'PROJET DE DÉMONSTRATION' : detail.projectKind === 'learning' ? 'PROJET D’APPRENTISSAGE' : detail.repository ? 'PROJET GITHUB' : 'PROJET'}</span><h2 id="project-title">{detail.label}</h2><p>{detail.description}</p><dl><dt>Début</dt><dd>{detail.startDate || 'Non renseignée'}</dd><dt>Fin</dt><dd>{detail.endDate || 'Non renseignée'}</dd>{detail.company && <><dt>{detail.isDemo ? 'Organisation fictive' : 'Organisation'}</dt><dd>{detail.company}</dd></>}<dt>Statut</dt><dd>{projectStatus(detail)}</dd>{detail.repositoryCreatedAt && <><dt>Dépôt créé le</dt><dd>{detail.repositoryCreatedAt.slice(0, 10)} (date GitHub)</dd></>}</dl>{detail.scopeNote && <p className="scope-note">{detail.scopeNote}</p>}<div className="tags">{detail.skills.map(item => <span key={item.id}>{item.label}</span>)}</div>{sourceUrl(detail.repository) && <a className="repository-link" href={sourceUrl(detail.repository)!} target="_blank" rel="noopener noreferrer">Voir le dépôt GitHub ↗</a>}{detail.sources?.length > 0 && <div className="source-links"><h3>Sources consultées</h3><ul>{detail.sources.map(source => sourceUrl(source) ? <li key={source}><a href={sourceUrl(source)!} target="_blank" rel="noopener noreferrer">{source.split('/blob/')[1]?.split('/').slice(1).join('/') || 'Source GitHub'} ↗</a></li> : null)}</ul>{detail.sourceCommit && <p>Révision consultée : {detail.sourceCommit.slice(0, 8)}</p>}</div>}<p className="uri">Identifiant RDF : {detail.id}</p></dialog></div>}
  </>;
}
createRoot(document.getElementById('root')!).render(<StrictMode><App /></StrictMode>);
