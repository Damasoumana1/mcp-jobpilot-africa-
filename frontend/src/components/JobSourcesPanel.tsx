import { useEffect, useRef, useState } from 'react';
import { ChevronDown, Database, ExternalLink, RefreshCw, Globe, Building2, Zap, CheckCircle2 } from 'lucide-react';
import type { Job } from '../types';
import { useLanguage } from '../i18n/LanguageContext';

type Provider = 'greenhouse' | 'lever' | 'remotive';

interface ImportResult {
  provider?: string;
  board?: string;
  saved: boolean;
  fetched: number;
  eligible: number;
  skipped_location: number;
  offers: Job[];
}

interface SchedulerStatus {
  enabled: boolean;
  is_running: boolean;
  interval_hours: number;
  last_run_at: string | null;
  next_run_at: string | null;
  run_count: number;
  last_summary?: {
    status: string;
    jobs_saved: number;
    sources_checked: number;
    alerts_sent: number;
  } | null;
}

export function JobSourcesPanel({ onImported }: { onImported: () => Promise<void> }) {
  const { lang } = useLanguage();
  const fr = lang === 'fr';
  const [open, setOpen] = useState(false);
  const [provider, setProvider] = useState<Provider>('greenhouse');
  const [board, setBoard] = useState('');
  const [company, setCompany] = useState('');
  const [category, setCategory] = useState('software-dev');
  const [limit, setLimit] = useState(30);
  const [result, setResult] = useState<ImportResult | null>(null);
  const [busy, setBusy] = useState<'preview' | 'save' | null>(null);
  const [error, setError] = useState('');
  const [refreshError, setRefreshError] = useState(false);
  const [visible, setVisible] = useState(10);
  const [schedulerStatus, setSchedulerStatus] = useState<SchedulerStatus | null>(null);
  const [triggeringCycle, setTriggeringCycle] = useState(false);
  const [cycleMessage, setCycleMessage] = useState('');
  const request = useRef<AbortController | null>(null);
  useEffect(() => () => request.current?.abort(), []);

  const invalidate = () => { setResult(null); setError(''); setRefreshError(false); setVisible(10); };
  const refresh = async () => {
    setRefreshError(false);
    try { await onImported(); } catch { setRefreshError(true); }
  };

  const fetchSchedulerStatus = async () => {
    try {
      const res = await fetch('/api/scheduler/status');
      if (res.ok) {
        setSchedulerStatus(await res.json());
      }
    } catch {
      // silent fallback
    }
  };

  useEffect(() => {
    if (open) {
      void fetchSchedulerStatus();
    }
  }, [open]);

  const runCycleNow = async () => {
    setTriggeringCycle(true);
    setCycleMessage('');
    try {
      const res = await fetch('/api/scheduler/run', { method: 'POST' });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || 'Erreur lors du cycle autonome');
      setCycleMessage(
        fr
          ? `Cycle terminé : ${data.sources_checked} sources vérifiées, ${data.jobs_saved} offres enregistrées, ${data.alerts_sent} alertes évaluées/envoyées.`
          : `Cycle completed: ${data.sources_checked} sources checked, ${data.jobs_saved} jobs saved, ${data.alerts_sent} alerts evaluated/sent.`
      );
      await refresh();
      await fetchSchedulerStatus();
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Erreur';
      setCycleMessage(`${fr ? 'Échec du cycle :' : 'Cycle failed:'} ${msg}`);
    } finally {
      setTriggeringCycle(false);
    }
  };

  const handleProviderChange = (p: Provider) => {
    setProvider(p);
    invalidate();
  };

  const collect = async (save: boolean) => {
    if (request.current) return;
    const controller = new AbortController();
    request.current = controller;
    setBusy(save ? 'save' : 'preview');
    setError('');
    setRefreshError(false);
    if (!save) setResult(null);

    let url = '/api/sources/greenhouse/import';
    let body: Record<string, unknown> = { board: board.trim(), company: company.trim(), save };

    if (provider === 'lever') {
      url = '/api/sources/lever/import';
      body = { site: board.trim(), company: company.trim(), save };
    } else if (provider === 'remotive') {
      url = '/api/sources/remote/import';
      body = { category: category.trim(), limit: Number(limit) || 30, save };
    }

    try {
      const response = await fetch(url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        signal: controller.signal,
        body: JSON.stringify(body),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || `HTTP ${response.status}`);
      if (!Array.isArray(data.offers) || data.saved !== save || typeof data.eligible !== 'number') {
        throw new Error(fr ? 'Réponse du connecteur invalide' : 'Invalid connector response');
      }
      setResult(data);
      setVisible(10);
      if (save) await refresh();
    } catch (cause) {
      if (!controller.signal.aborted) {
        const detail = cause instanceof Error ? cause.message : (fr ? 'Erreur de connexion' : 'Connection error');
        setError(save
          ? `${fr ? 'Import non confirmé. Vérifiez le catalogue avant de réessayer.' : 'Import not confirmed. Check the catalogue before retrying.'} ${detail}`
          : `${fr ? 'Aperçu indisponible.' : 'Preview unavailable.'} ${detail}`);
      }
    } finally {
      if (!controller.signal.aborted) setBusy(null);
      request.current = null;
    }
  };

  const inputClass = 'w-full bg-slate-950 border border-slate-700 rounded-xl px-3 py-2.5 text-sm text-white disabled:opacity-60';

  const isFormValid = provider === 'remotive'
    ? category.trim().length > 0 && limit >= 1
    : board.trim().length > 0 && company.trim().length > 0;

  return (
    <section className="rounded-2xl border border-slate-800 bg-[#0d1424] overflow-hidden">
      <button
        type="button"
        onClick={() => setOpen(!open)}
        aria-expanded={open}
        aria-controls="job-sources-content"
        className="w-full flex items-center gap-3 p-5 text-left hover:bg-slate-800/30 transition-colors"
      >
        <Database className="w-5 h-5 text-cyan-400 shrink-0" />
        <span className="flex-1">
          <span className="flex items-center gap-2">
            <span className="block font-semibold text-white">
              {fr ? 'Sourcing & Scraping ATS · Greenhouse, Lever & Remotive' : 'ATS Sourcing & Remote Feeds · Greenhouse, Lever & Remotive'}
            </span>
            <span className="hidden sm:inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[11px] font-semibold bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse"></span>
              {fr ? 'Autonome' : 'Autonomous'}
            </span>
          </span>
          <span className="block text-xs text-slate-400 mt-1">
            {fr
              ? 'Connecteurs publics directs sans clé API : synchronisation autonome en arrière-plan et imports ciblés.'
              : 'Direct public connectors without API keys: autonomous background sync and targeted imports.'}
          </span>
        </span>
        <ChevronDown className={`w-4 h-4 text-slate-400 transition-transform ${open ? 'rotate-180' : ''}`} />
      </button>

      <div id="job-sources-content" hidden={!open} className="border-t border-slate-800 p-5 space-y-5">
        {/* Autonomous Background Sync Banner */}
        <div className="rounded-xl border border-indigo-500/30 bg-gradient-to-r from-indigo-950/40 via-purple-950/20 to-slate-900/60 p-4 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2.5">
              <div className="relative flex items-center justify-center p-2 rounded-lg bg-indigo-500/10 border border-indigo-500/20 text-indigo-300">
                <Zap className="w-4 h-4" />
              </div>
              <div>
                <span className="text-[11px] font-semibold uppercase tracking-wider text-indigo-400">
                  {fr ? 'Moteur de Recherche Autonome' : 'Autonomous Search Engine'}
                </span>
                <h4 className="text-sm font-semibold text-white flex items-center gap-2">
                  <span>
                    {fr
                      ? `Synchronisation automatique active (toutes les ${schedulerStatus?.interval_hours || 6}h)`
                      : `Active background sync (every ${schedulerStatus?.interval_hours || 6}h)`}
                  </span>
                  <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse"></span>
                </h4>
              </div>
            </div>
            <button
              type="button"
              onClick={() => void runCycleNow()}
              disabled={triggeringCycle}
              className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold shadow-sm transition-colors disabled:opacity-50"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${triggeringCycle ? 'animate-spin' : ''}`} />
              {triggeringCycle ? (fr ? 'Cycle en cours…' : 'Running cycle…') : (fr ? 'Lancer un cycle maintenant' : 'Run cycle now')}
            </button>
          </div>
          <p className="text-xs text-slate-400">
            {fr
              ? 'Le serveur scrute automatiquement et périodiquement les portails Greenhouse, Lever et Remotive, filtre les opportunités pour l’Afrique et alerte les candidats correspondants par Telegram ou WhatsApp.'
              : 'The server autonomously scans Greenhouse, Lever and Remotive feeds in background, filters African & remote roles, and alerts matching candidates via Telegram or WhatsApp.'}
          </p>
          {schedulerStatus?.last_run_at && (
            <div className="flex flex-wrap items-center gap-4 text-[11px] text-slate-400 border-t border-slate-800/80 pt-2.5">
              <span>
                {fr ? 'Dernier cycle : ' : 'Last cycle: '}
                <strong className="text-slate-300">{new Date(schedulerStatus.last_run_at).toLocaleString()}</strong>
              </span>
              {schedulerStatus.next_run_at && (
                <span>
                  {fr ? 'Prochain cycle : ' : 'Next cycle: '}
                  <strong className="text-indigo-300">{new Date(schedulerStatus.next_run_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</strong>
                </span>
              )}
              {schedulerStatus.last_summary && (
                <span className="text-emerald-300 inline-flex items-center gap-1 font-medium">
                  <CheckCircle2 className="w-3 h-3" />
                  {schedulerStatus.last_summary.jobs_saved} {fr ? 'offres enregistrées' : 'jobs saved'} · {schedulerStatus.last_summary.alerts_sent} {fr ? 'alertes envoyées' : 'alerts sent'}
                </span>
              )}
            </div>
          )}
          {cycleMessage && (
            <div className="text-xs p-2.5 rounded-lg bg-indigo-950/60 border border-indigo-800/40 text-indigo-200">
              {cycleMessage}
            </div>
          )}
        </div>

        {/* Provider Switcher Tabs */}
        <div className="flex flex-wrap gap-2 p-1 bg-slate-900/60 rounded-xl border border-slate-800 w-fit">
          <button
            type="button"
            onClick={() => handleProviderChange('greenhouse')}
            className={`px-3 py-1.5 rounded-lg text-xs font-semibold flex items-center gap-1.5 transition-colors ${
              provider === 'greenhouse' ? 'bg-cyan-500/20 text-cyan-300 border border-cyan-500/30' : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            <Building2 className="w-3.5 h-3.5" />
            Greenhouse ATS
          </button>
          <button
            type="button"
            onClick={() => handleProviderChange('lever')}
            className={`px-3 py-1.5 rounded-lg text-xs font-semibold flex items-center gap-1.5 transition-colors ${
              provider === 'lever' ? 'bg-indigo-500/20 text-indigo-300 border border-indigo-500/30' : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            <Building2 className="w-3.5 h-3.5" />
            Lever ATS
          </button>
          <button
            type="button"
            onClick={() => handleProviderChange('remotive')}
            className={`px-3 py-1.5 rounded-lg text-xs font-semibold flex items-center gap-1.5 transition-colors ${
              provider === 'remotive' ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/30' : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            <Globe className="w-3.5 h-3.5" />
            Remotive Remote Feed
          </button>
        </div>

        <form onSubmit={event => { event.preventDefault(); void collect(false); }} className="grid sm:grid-cols-2 gap-4">
          {provider === 'remotive' ? (
            <>
              <label className="text-sm text-slate-300" htmlFor="remote-category">
                {fr ? 'Catégorie d’ingénierie' : 'Job category'}
                <select
                  id="remote-category"
                  value={category}
                  onChange={event => { setCategory(event.target.value); invalidate(); }}
                  disabled={!!busy}
                  className={`${inputClass} mt-2`}
                >
                  <option value="software-dev">Software Development (Fullstack, Backend, Frontend)</option>
                  <option value="data">Data & AI</option>
                  <option value="devops">DevOps & Cloud</option>
                  <option value="product">Product Management</option>
                  <option value="qa">QA & Testing</option>
                </select>
              </label>

              <label className="text-sm text-slate-300" htmlFor="remote-limit">
                {fr ? 'Nombre d’annonces à explorer' : 'Fetch limit'}
                <input
                  id="remote-limit"
                  type="number"
                  min={1}
                  max={100}
                  value={limit}
                  onChange={event => { setLimit(Number(event.target.value)); invalidate(); }}
                  disabled={!!busy}
                  className={`${inputClass} mt-2`}
                />
              </label>

              <p className="sm:col-span-2 text-xs text-slate-400">
                {fr
                  ? 'Filtre automatiquement les offres mondiales (Worldwide/Anywhere) et celles mentionnant les pays membres de l’Union Africaine.'
                  : 'Automatically filters for Worldwide/Anywhere remote roles and opportunities targeting African Union member states.'}
              </p>
            </>
          ) : (
            <>
              <label className="text-sm text-slate-300" htmlFor="source-board">
                {provider === 'lever'
                  ? (fr ? 'Identifiant du site Lever (ex: paystack, wave)' : 'Lever site token (e.g. paystack, wave)')
                  : (fr ? 'Identifiant du portail Greenhouse (ex: canonical)' : 'Greenhouse board token (e.g. canonical)')}
                <input
                  id="source-board"
                  value={board}
                  onChange={event => { setBoard(event.target.value); invalidate(); }}
                  required
                  pattern="[a-zA-Z0-9_-]{1,100}"
                  maxLength={100}
                  disabled={!!busy}
                  autoComplete="off"
                  placeholder={provider === 'lever' ? 'wave' : 'canonical'}
                  className={`${inputClass} mt-2`}
                />
              </label>

              <label className="text-sm text-slate-300" htmlFor="source-company">
                {fr ? 'Nom de l’entreprise' : 'Company name'}
                <input
                  id="source-company"
                  value={company}
                  onChange={event => { setCompany(event.target.value); invalidate(); }}
                  required
                  maxLength={300}
                  disabled={!!busy}
                  placeholder={provider === 'lever' ? 'Wave Mobile Money' : 'Canonical'}
                  className={`${inputClass} mt-2`}
                />
              </label>

              <p className="sm:col-span-2 text-xs text-slate-400">
                {provider === 'lever'
                  ? (fr ? 'Utilise l’API publique https://api.lever.co/v0/postings/{site}?mode=json' : 'Queries Lever public API https://api.lever.co/v0/postings/{site}?mode=json')
                  : (fr ? 'Utilise l’API publique Greenhouse Boards sans authentification requise.' : 'Queries public Greenhouse Boards API without authentication.')}
              </p>
            </>
          )}

          <button
            type="submit"
            disabled={!!busy || !isFormValid}
            className="sm:col-span-2 justify-self-start rounded-xl bg-cyan-500/10 border border-cyan-500/30 text-cyan-300 px-4 py-2 text-sm font-semibold disabled:opacity-50 flex gap-2 items-center"
          >
            {busy && <RefreshCw className="w-4 h-4 animate-spin" />}
            {busy === 'preview' ? (fr ? 'Collecte en cours…' : 'Fetching…') : (fr ? 'Prévisualiser les offres' : 'Preview jobs')}
          </button>
        </form>

        <p className="text-xs text-slate-400 leading-relaxed">
          {fr
            ? 'Seules les annonces ciblant l’Afrique ou les postes éligibles au télétravail mondial sont retenues. Les compétences sont extraites et associées automatiquement.'
            : 'Only postings targeting Africa or worldwide remote-eligible postings are retained. Skills are extracted and linked automatically.'}
        </p>

        {error && <p role="alert" className="rounded-xl border border-rose-500/30 bg-rose-500/10 p-3 text-sm text-rose-300">{error}</p>}

        {result && (
          <div className="space-y-4">
            <div
              role="status"
              className={`rounded-xl border p-4 ${
                result.saved ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-300' : 'border-slate-700 text-slate-200'
              }`}
            >
              <p className="font-semibold">
                {result.saved
                  ? (fr ? `${result.eligible} offre(s) enregistrée(s) ou actualisée(s).` : `${result.eligible} job(s) saved or updated.`)
                  : (fr ? 'Aperçu uniquement : aucune offre enregistrée.' : 'Preview only: no jobs saved.')}
              </p>
              <p className="text-sm mt-1">
                {result.fetched} {fr ? 'annonces reçues' : 'postings fetched'} · {result.eligible} {fr ? 'retenues' : 'retained'} · {result.skipped_location} {fr ? 'ignorées pour leur localisation' : 'skipped by location'}
              </p>
            </div>

            {!result.eligible && (
              <p className="text-sm text-slate-300">
                {fr
                  ? 'Aucune offre retenue avec ces paramètres. Essayez un autre identifiant ou une autre catégorie.'
                  : 'No jobs retained with these parameters. Try another token or category.'}
              </p>
            )}

            <ul className="space-y-3">
              {result.offers.slice(0, visible).map(offer => (
                <li key={offer.id} className="rounded-xl bg-slate-950/60 border border-slate-800 p-4 space-y-2">
                  <div className="flex flex-wrap justify-between gap-2">
                    <h3 className="font-semibold text-white break-words">{offer.title}</h3>
                    <span className="text-xs px-2 py-0.5 rounded bg-cyan-950 border border-cyan-800 text-cyan-300 font-mono">
                      {offer.source || provider}
                    </span>
                  </div>
                  <p className="text-sm text-slate-300">
                    {offer.company} · {offer.source_location || offer.country}
                    {offer.remote_allowed ? (
                      <span className="ml-2 text-xs text-emerald-400 bg-emerald-950/60 px-1.5 py-0.5 rounded border border-emerald-800/40">
                        Remote OK
                      </span>
                    ) : null}
                  </p>
                  <p className="text-xs text-slate-400">
                    {fr ? 'Compétences détectées : ' : 'Detected skills: '}
                    {offer.skills?.join(', ') || (fr ? 'non détectées' : 'none detected')}
                  </p>
                  {offer.application_url?.startsWith('https://') && (
                    <a
                      className="inline-flex items-center gap-1 text-xs text-cyan-300 hover:underline"
                      href={offer.application_url}
                      target="_blank"
                      rel="noreferrer"
                    >
                      {fr ? 'Voir l’annonce employeur' : 'View employer posting'}
                      <ExternalLink className="w-3 h-3" />
                    </a>
                  )}
                </li>
              ))}
            </ul>

            {result.offers.length > visible && (
              <button
                type="button"
                className="text-sm text-cyan-300"
                onClick={() => setVisible(value => value + 10)}
              >
                {fr ? 'Afficher plus d’offres' : 'Show more jobs'} ({visible}/{result.offers.length})
              </button>
            )}

            {!!result.eligible && !result.saved && (
              <div className="space-y-2">
                <p className="text-xs text-slate-400">
                  {fr
                    ? 'L’import enregistre les offres sélectionnées dans votre base locale avec traçabilité et détection de compétences.'
                    : 'Import records selected postings into your local database with provenance tracking and skill matching.'}
                </p>
                <button
                  type="button"
                  disabled={!!busy}
                  onClick={() => void collect(true)}
                  className="rounded-xl bg-emerald-500 text-slate-950 px-4 py-2 font-semibold text-sm disabled:opacity-50"
                >
                  {busy === 'save' ? (fr ? 'Import en cours…' : 'Importing…') : (fr ? 'Importer dans le catalogue' : 'Import into catalogue')}
                </button>
              </div>
            )}

            {refreshError && (
              <div role="alert" className="text-sm text-amber-300">
                <p>{fr ? 'Import enregistré, mais le catalogue affiché n’a pas pu être actualisé.' : 'Import saved, but the displayed catalogue could not be refreshed.'}</p>
                <button type="button" onClick={() => void refresh()} className="underline">{fr ? 'Actualiser le catalogue' : 'Refresh catalogue'}</button>
              </div>
            )}
          </div>
        )}
      </div>
    </section>
  );
}
