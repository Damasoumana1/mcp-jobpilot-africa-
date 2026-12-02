import React, { useEffect, useState } from 'react';
import { Building2, Search, Download, ShieldCheck, Plus, Users, Briefcase } from 'lucide-react';
import { useLanguage } from '../i18n/LanguageContext';

interface DiscoverableCandidate {
  id: string;
  full_name: string;
  country: string;
  city?: string;
  education?: string;
  summary?: string;
  skills: string[];
}

interface RecruiterJob {
  id: string;
  title: string;
  company: string;
  country?: string;
  remote_allowed?: number | boolean;
  applicants_count?: number;
}

interface AuditLogEntry {
  id: number;
  action: string;
  resource_type: string;
  resource_id?: string;
  status: string;
  created_at: string;
}

export const RecruiterTab: React.FC<{ isAuthenticated: boolean; onJobPublished: () => void }> = ({
  isAuthenticated,
  onJobPublished,
}) => {
  const { lang } = useLanguage();
  const fr = lang === 'fr';
  const [keywords, setKeywords] = useState('');
  const [country, setCountry] = useState('');
  const [skill, setSkill] = useState('');
  const [talents, setTalents] = useState<DiscoverableCandidate[]>([]);
  const [recruiterJobs, setRecruiterJobs] = useState<RecruiterJob[]>([]);
  const [auditLogs, setAuditLogs] = useState<AuditLogEntry[]>([]);
  const [loadingTalents, setLoadingTalents] = useState(false);

  const [jobId, setJobId] = useState('');
  const [jobTitle, setJobTitle] = useState('');
  const [jobCompany, setJobCompany] = useState('');
  const [jobCountry, setJobCountry] = useState('Senegal');
  const [jobSkills, setJobSkills] = useState('Python, FastAPI, PostgreSQL');
  const [jobMessage, setJobMessage] = useState('');

  const searchTalents = async () => {
    setLoadingTalents(true);
    try {
      const params = new URLSearchParams();
      if (keywords.trim()) params.set('keywords', keywords.trim());
      if (country.trim()) params.set('country', country.trim());
      if (skill.trim()) params.set('skill', skill.trim());
      const res = await fetch(`/api/recruiter/candidates?${params.toString()}`);
      if (res.ok) {
        setTalents(await res.json());
      }
    } finally {
      setLoadingTalents(false);
    }
  };

  const loadWorkspace = async () => {
    const resJobs = await fetch('/api/recruiter/jobs');
    if (resJobs.ok) setRecruiterJobs(await resJobs.json());
    if (isAuthenticated) {
      const resAudit = await fetch('/api/audit-logs?limit=10');
      if (resAudit.ok) setAuditLogs(await resAudit.json());
    }
  };

  useEffect(() => {
    void searchTalents();
    void loadWorkspace();
  }, [isAuthenticated]);

  const publishJob = async (e: React.FormEvent) => {
    e.preventDefault();
    setJobMessage('');
    const res = await fetch('/api/recruiter/jobs', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        id: jobId.trim() || `REC-${Date.now()}`,
        title: jobTitle.trim(),
        company: jobCompany.trim(),
        country: jobCountry.trim(),
        remote_allowed: true,
        skills: jobSkills.split(',').map((s) => s.trim()).filter(Boolean),
      }),
    });
    const data = await res.json();
    if (!res.ok) {
      setJobMessage(data.error || (fr ? 'Authentification requise' : 'Authentication required'));
      return;
    }
    setJobMessage(fr ? `Offre "${data.title}" publiée dans votre espace.` : `Job "${data.title}" published.`);
    setJobId('');
    setJobTitle('');
    await loadWorkspace();
    onJobPublished();
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-[#0d1424] border border-slate-800 rounded-3xl p-6 shadow-xl">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="p-3 rounded-2xl bg-indigo-500/10 border border-indigo-500/30 text-indigo-400">
              <Building2 className="w-6 h-6" />
            </div>
            <div>
              <h2 className="text-xl font-bold font-display text-white">
                {fr ? 'Espace Recruteur & Vivier de Talents (Opt-in)' : 'Recruiter Workspace & Opt-in Talent Pool'}
              </h2>
              <p className="text-xs sm:text-sm text-slate-400">
                {fr
                  ? 'Découvrez uniquement les candidats ayant explicitement autorisé leur visibilité recruteur, gérez vos offres et exportez en CSV ATS.'
                  : 'Discover only candidates who explicitly opted into recruiter visibility, manage owned jobs, and export ATS CSV.'}
              </p>
            </div>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Talent Search */}
        <div className="bg-[#0d1424] border border-slate-800 rounded-2xl p-6 space-y-4">
          <div className="flex items-center gap-2 text-white font-semibold">
            <Users className="w-5 h-5 text-emerald-400" />
            <span>{fr ? 'Talents Disponibles (Consentement Opt-in)' : 'Discoverable Talent Pool'}</span>
          </div>

          <div className="grid sm:grid-cols-3 gap-2">
            <input
              value={keywords}
              onChange={(e) => setKeywords(e.target.value)}
              placeholder={fr ? 'Mots-clés...' : 'Keywords...'}
              className="bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-xs text-white"
            />
            <input
              value={country}
              onChange={(e) => setCountry(e.target.value)}
              placeholder={fr ? 'Pays (ex: Kenya)' : 'Country'}
              className="bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-xs text-white"
            />
            <input
              value={skill}
              onChange={(e) => setSkill(e.target.value)}
              placeholder={fr ? 'Compétence (Python)' : 'Skill'}
              className="bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-xs text-white"
            />
          </div>

          <button
            type="button"
            onClick={() => void searchTalents()}
            disabled={loadingTalents}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 text-xs font-semibold hover:bg-emerald-500/25"
          >
            <Search className="w-3.5 h-3.5" />
            {loadingTalents ? (fr ? 'Recherche...' : 'Searching...') : (fr ? 'Rechercher des talents' : 'Search talents')}
          </button>

          {talents.length === 0 ? (
            <p className="text-xs text-slate-400 py-4 border border-dashed border-slate-800 rounded-xl text-center">
              {fr
                ? 'Aucun candidat opt-in trouvé pour ces critères. Activez "Visible par les recruteurs" dans Mon Profil pour tester.'
                : 'No opt-in candidates found. Enable recruiter visibility in My Profile to test.'}
            </p>
          ) : (
            <ul className="space-y-3 max-h-96 overflow-y-auto pr-1">
              {talents.map((cand) => (
                <li key={cand.id} className="rounded-xl bg-slate-950/70 border border-slate-800 p-4 space-y-2">
                  <div className="flex justify-between items-start">
                    <div>
                      <h4 className="font-semibold text-white text-sm">{cand.full_name}</h4>
                      <p className="text-xs text-slate-400">{cand.country} {cand.city ? `• ${cand.city}` : ''}</p>
                    </div>
                    <span className="text-[11px] px-2 py-0.5 rounded-full bg-emerald-500/10 text-emerald-300 border border-emerald-500/20">
                      Opt-in
                    </span>
                  </div>
                  {cand.summary && <p className="text-xs text-slate-300 line-clamp-2">{cand.summary}</p>}
                  <div className="flex flex-wrap gap-1.5">
                    {cand.skills.map((s) => (
                      <span key={s} className="text-[11px] px-2 py-0.5 rounded bg-slate-900 border border-slate-700 text-slate-300 font-mono">
                        {s}
                      </span>
                    ))}
                  </div>
                </li>
              ))}
            </ul>
          )}
        </div>

        {/* Recruiter Job Publisher + ATS Export */}
        <div className="bg-[#0d1424] border border-slate-800 rounded-2xl p-6 space-y-4">
          <div className="flex items-center gap-2 text-white font-semibold">
            <Briefcase className="w-5 h-5 text-cyan-400" />
            <span>{fr ? 'Publier & Exporter (ATS CSV)' : 'Publish Jobs & ATS Export'}</span>
          </div>

          <form onSubmit={(e) => void publishJob(e)} className="space-y-3">
            <div className="grid sm:grid-cols-2 gap-3">
              <input
                value={jobTitle}
                onChange={(e) => setJobTitle(e.target.value)}
                required
                placeholder={fr ? 'Intitulé du poste' : 'Job title'}
                className="bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-xs text-white"
              />
              <input
                value={jobCompany}
                onChange={(e) => setJobCompany(e.target.value)}
                required
                placeholder={fr ? 'Entreprise' : 'Company'}
                className="bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-xs text-white"
              />
              <input
                value={jobCountry}
                onChange={(e) => setJobCountry(e.target.value)}
                placeholder={fr ? 'Pays' : 'Country'}
                className="bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-xs text-white"
              />
              <input
                value={jobSkills}
                onChange={(e) => setJobSkills(e.target.value)}
                placeholder={fr ? 'Compétences (virgules)' : 'Skills (comma separated)'}
                className="bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-xs text-white"
              />
            </div>
            <button
              type="submit"
              disabled={!isAuthenticated}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-cyan-500 text-slate-950 text-xs font-semibold hover:bg-cyan-400 disabled:opacity-50"
            >
              <Plus className="w-3.5 h-3.5" />
              {fr ? 'Publier l’offre entreprise' : 'Publish company job'}
            </button>
            {!isAuthenticated && (
              <p className="text-[11px] text-amber-300">
                {fr ? 'Connectez-vous pour publier des offres et exporter les candidatures ATS.' : 'Sign in to publish jobs and export ATS CSV.'}
              </p>
            )}
            {jobMessage && <p className="text-xs text-emerald-300">{jobMessage}</p>}
          </form>

          <div className="pt-3 border-t border-slate-800 space-y-2">
            <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              {fr ? 'Offres & Export ATS' : 'Jobs & ATS Export'}
            </h4>
            <ul className="space-y-2 max-h-52 overflow-y-auto">
              {recruiterJobs.slice(0, 10).map((job) => (
                <li key={job.id} className="flex items-center justify-between gap-2 rounded-xl bg-slate-950/60 border border-slate-800 px-3 py-2">
                  <div className="min-w-0">
                    <p className="text-xs font-semibold text-white truncate">{job.title}</p>
                    <p className="text-[11px] text-slate-400">{job.company} • {job.applicants_count ?? 0} {fr ? 'candidature(s)' : 'applicant(s)'}</p>
                  </div>
                  {isAuthenticated && (
                    <a
                      href={`/api/recruiter/jobs/${encodeURIComponent(job.id)}/export`}
                      className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-slate-900 border border-slate-700 text-[11px] text-cyan-300 hover:border-cyan-500/50 shrink-0"
                    >
                      <Download className="w-3 h-3" />
                      CSV
                    </a>
                  )}
                </li>
              ))}
            </ul>
          </div>
        </div>
      </div>

      {/* Security Audit Log */}
      {isAuthenticated && auditLogs.length > 0 && (
        <div className="bg-[#0d1424] border border-slate-800 rounded-2xl p-6 space-y-3">
          <div className="flex items-center gap-2 text-white font-semibold text-sm">
            <ShieldCheck className="w-4 h-4 text-emerald-400" />
            <span>{fr ? 'Journal d’Audit Sécurité (Actions récentes)' : 'Security Audit Log'}</span>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-slate-300">
              <thead className="text-slate-400 border-b border-slate-800">
                <tr>
                  <th className="py-2 pr-3">Action</th>
                  <th className="py-2 pr-3">Ressource</th>
                  <th className="py-2 pr-3">Statut</th>
                  <th className="py-2">Date</th>
                </tr>
              </thead>
              <tbody>
                {auditLogs.map((log) => (
                  <tr key={log.id} className="border-b border-slate-800/50">
                    <td className="py-1.5 pr-3 font-mono text-cyan-300">{log.action}</td>
                    <td className="py-1.5 pr-3">{log.resource_type} {log.resource_id ? `(${log.resource_id})` : ''}</td>
                    <td className="py-1.5 pr-3 text-emerald-400">{log.status}</td>
                    <td className="py-1.5 text-slate-400">{new Date(log.created_at).toLocaleString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};
