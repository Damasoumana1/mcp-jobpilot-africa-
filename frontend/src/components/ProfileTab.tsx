import React, { useEffect, useState } from 'react';
import {
  User,
  MapPin,
  Mail,
  Globe,
  Briefcase,
  GraduationCap,
  Award,
  Sparkles,
  FileText,
  Layers,
  Plus,
  Trash2,
  GitCompare,
  Eye,
} from 'lucide-react';
import type { Candidate, Job } from '../types';
import { useLanguage } from '../i18n/LanguageContext';

interface ResumeVariant {
  id: string;
  label: string;
  target_role: string;
  summary: string;
  skills: string[];
  is_default: boolean;
}

interface TailorDiffItem {
  field: string;
  before: string | string[];
  after: string | string[];
}

interface TailorResult {
  job_title: string;
  company: string;
  matched_skills: string[];
  missing_keywords: string[];
  prioritized_skills: string[];
  tailored_summary: string;
  diff: TailorDiffItem[];
}

interface ProfileTabProps {
  candidate: Candidate;
  jobs?: Job[];
  onExploreJobs: () => void;
  onOpenResumeParser?: () => void;
}

export const ProfileTab: React.FC<ProfileTabProps> = ({
  candidate,
  jobs = [],
  onExploreJobs,
  onOpenResumeParser,
}) => {
  const { t, lang } = useLanguage();
  const fr = lang === 'fr';
  const [variants, setVariants] = useState<ResumeVariant[]>([]);
  const [newLabel, setNewLabel] = useState('');
  const [newRole, setNewRole] = useState('');
  const [newSkills, setNewSkills] = useState('');
  const [newSummary, setNewSummary] = useState('');
  const [selectedVariantId, setSelectedVariantId] = useState('');
  const [selectedJobId, setSelectedJobId] = useState('');
  const [tailorResult, setTailorResult] = useState<TailorResult | null>(null);
  const [openToRecruiters, setOpenToRecruiters] = useState(
    Boolean((candidate as Candidate & { open_to_recruiters?: boolean | number }).open_to_recruiters)
  );
  const [visibilityMsg, setVisibilityMsg] = useState('');

  const loadVariants = async () => {
    try {
      const res = await fetch(`/api/candidates/${encodeURIComponent(candidate.id)}/variants`);
      if (res.ok) {
        setVariants(await res.json());
      }
    } catch {
      // silent
    }
  };

  useEffect(() => {
    void loadVariants();
  }, [candidate.id]);

  const handleCreateVariant = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newLabel.trim()) return;
    const res = await fetch(`/api/candidates/${encodeURIComponent(candidate.id)}/variants`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        label: newLabel.trim(),
        target_role: newRole.trim(),
        summary: newSummary.trim(),
        skills: newSkills.split(',').map((s) => s.trim()).filter(Boolean),
      }),
    });
    if (res.ok) {
      setNewLabel('');
      setNewRole('');
      setNewSkills('');
      setNewSummary('');
      await loadVariants();
    }
  };

  const handleDeleteVariant = async (variantId: string) => {
    const res = await fetch(
      `/api/candidates/${encodeURIComponent(candidate.id)}/variants/${encodeURIComponent(variantId)}`,
      { method: 'DELETE' }
    );
    if (res.ok) {
      if (selectedVariantId === variantId) setSelectedVariantId('');
      await loadVariants();
    }
  };

  const handleTailor = async () => {
    if (!selectedJobId) return;
    const res = await fetch(`/api/candidates/${encodeURIComponent(candidate.id)}/tailor`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        job_id: selectedJobId,
        variant_id: selectedVariantId || null,
        language: fr ? 'fr' : 'en',
      }),
    });
    if (res.ok) {
      setTailorResult(await res.json());
    }
  };

  const handleToggleVisibility = async () => {
    const nextValue = !openToRecruiters;
    const res = await fetch(`/api/candidates/${encodeURIComponent(candidate.id)}/visibility`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ open_to_recruiters: nextValue }),
    });
    if (res.ok) {
      setOpenToRecruiters(nextValue);
      setVisibilityMsg(
        nextValue
          ? (fr ? 'Profil visible dans le vivier recruteurs (Opt-in activé).' : 'Visible in recruiter talent pool.')
          : (fr ? 'Profil masqué aux recruteurs.' : 'Hidden from recruiter searches.')
      );
    }
  };

  return (
    <div className="space-y-6">
      {/* Hero Profile Header */}
      <div className="bg-[#0d1424] border border-slate-800 rounded-3xl p-6 sm:p-8 shadow-2xl relative overflow-hidden">
        <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-6">
          <div className="flex items-center space-x-5">
            <div className="w-20 h-20 rounded-2xl bg-gradient-to-tr from-emerald-500 via-teal-400 to-cyan-500 p-0.5 shadow-xl shadow-emerald-500/20">
              <div className="w-full h-full bg-[#0a0f1d] rounded-[14px] flex items-center justify-center">
                <User className="w-10 h-10 text-emerald-400" />
              </div>
            </div>

            <div className="space-y-1">
              <div className="flex items-center space-x-2">
                <h2 className="text-xl sm:text-2xl font-bold font-display text-white">
                  {candidate.name}
                </h2>
                <span className="px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-emerald-500/10 text-emerald-400 border border-emerald-500/30">
                  {candidate.available == null
                    ? (fr ? 'Disponibilité non renseignée' : 'Availability not provided')
                    : candidate.available ? t.profile.available : t.profile.busy}
                </span>
              </div>
              <p className="text-sm font-medium text-emerald-400">
                {candidate.desired_role}
              </p>
              <div className="flex flex-wrap items-center gap-3 text-xs text-slate-400 pt-1">
                <span className="flex items-center gap-1">
                  <MapPin className="w-3.5 h-3.5 text-slate-500" /> {candidate.country}
                </span>
                <span className="flex items-center gap-1">
                  <Briefcase className="w-3.5 h-3.5 text-slate-500" />{' '}
                  {candidate.experience_years == null
                    ? (fr ? 'Expérience non renseignée' : 'Experience not provided')
                    : `${candidate.experience_years} ${t.profile.experience_years}`}
                </span>
                <span className="flex items-center gap-1">
                  <Mail className="w-3.5 h-3.5 text-slate-500" /> {candidate.email}
                </span>
              </div>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-3 shrink-0">
            <button
              type="button"
              onClick={() => void handleToggleVisibility()}
              className={`flex items-center space-x-2 px-3.5 py-2 rounded-xl text-xs font-semibold border transition-all ${
                openToRecruiters
                  ? 'bg-indigo-500/20 border-indigo-400/50 text-indigo-200'
                  : 'bg-slate-900 border-slate-700 text-slate-300 hover:border-slate-500'
              }`}
            >
              <Eye className="w-4 h-4" />
              <span>
                {openToRecruiters
                  ? (fr ? 'Visible recruteurs : OUI' : 'Recruiter Opt-in: ON')
                  : (fr ? 'Visible recruteurs : NON' : 'Recruiter Opt-in: OFF')}
              </span>
            </button>

            {onOpenResumeParser && (
              <button
                onClick={onOpenResumeParser}
                className="flex items-center space-x-2 px-4 py-2.5 rounded-xl text-sm font-semibold bg-slate-900/90 hover:bg-slate-800 text-emerald-400 border border-slate-700 hover:border-emerald-500/50 transition-all shadow-md"
              >
                <FileText className="w-4 h-4 text-emerald-400" />
                <span>{t.profile.scan_cv}</span>
              </button>
            )}

            <button
              onClick={onExploreJobs}
              className="flex items-center space-x-2 px-5 py-2.5 rounded-xl text-sm font-semibold bg-emerald-500 hover:bg-emerald-400 text-slate-950 shadow-lg shadow-emerald-500/20 transition-all"
            >
              <Sparkles className="w-4 h-4" />
              <span>{t.profile.explore_jobs}</span>
            </button>
          </div>
        </div>
        {visibilityMsg && <p className="text-xs text-indigo-300 mt-3">{visibilityMsg}</p>}
      </div>

      {/* Grid of details */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="md:col-span-2 bg-[#0d1424] border border-slate-800 rounded-2xl p-6 shadow-xl space-y-4">
          <div className="flex items-center space-x-2 text-white font-bold font-display text-base">
            <Award className="w-5 h-5 text-emerald-400" />
            <span>{t.profile.skills_title}</span>
          </div>
          <div className="flex flex-wrap gap-2 pt-2">
            {candidate.skills.map((skill, index) => (
              <span
                key={index}
                className="px-3 py-1.5 rounded-xl text-xs sm:text-sm font-mono font-medium bg-slate-900 border border-slate-700 text-slate-200 hover:border-emerald-500/50 transition-colors"
              >
                {skill}
              </span>
            ))}
          </div>

          {candidate.bio && (
            <div className="pt-4 border-t border-slate-800 space-y-2">
              <span className="text-xs uppercase font-semibold text-slate-400 tracking-wider">
                {t.profile.pitch_title}
              </span>
              <p className="text-sm text-slate-300 leading-relaxed">{candidate.bio}</p>
            </div>
          )}
        </div>

        <div className="bg-[#0d1424] border border-slate-800 rounded-2xl p-6 shadow-xl space-y-4">
          <div className="flex items-center space-x-2 text-white font-bold font-display text-base">
            <GraduationCap className="w-5 h-5 text-cyan-400" />
            <span>{t.profile.education_title}</span>
          </div>

          <div className="space-y-3 text-xs sm:text-sm text-slate-300">
            <div>
              <span className="text-xs font-semibold text-slate-400 block">Formation</span>
              <p className="font-medium text-white mt-0.5">
                {candidate.education || 'Master / Licence en Génie Logiciel'}
              </p>
            </div>

            {candidate.portfolio_url && (
              <div>
                <span className="text-xs font-semibold text-slate-400 block">Lien Portfolio / GitHub</span>
                <a
                  href={candidate.portfolio_url}
                  target="_blank"
                  rel="noreferrer"
                  className="text-emerald-400 hover:underline flex items-center gap-1 mt-0.5"
                >
                  <Globe className="w-3.5 h-3.5" />
                  <span>{candidate.portfolio_url}</span>
                </a>
              </div>
            )}

            <div className="pt-2">
              <span className="text-xs font-semibold text-slate-400 block">{t.profile.mcp_id}</span>
              <code className="text-xs text-slate-300 bg-slate-900 px-2 py-1 rounded border border-slate-800 block mt-1">
                {candidate.id}
              </code>
            </div>
          </div>
        </div>
      </div>

      {/* Multi-CV Variants & Targeted Job Tailoring */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-[#0d1424] border border-slate-800 rounded-2xl p-6 space-y-4">
          <div className="flex items-center gap-2 text-white font-semibold">
            <Layers className="w-5 h-5 text-emerald-400" />
            <span>{fr ? 'CV Multiples & Variantes de Profil' : 'Multiple CV Variants'}</span>
          </div>

          <form onSubmit={(e) => void handleCreateVariant(e)} className="space-y-2.5">
            <div className="grid sm:grid-cols-2 gap-2.5">
              <input
                value={newLabel}
                onChange={(e) => setNewLabel(e.target.value)}
                required
                placeholder={fr ? 'Nom (ex: CV Backend Python)' : 'Label (e.g. Python Backend)'}
                className="bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-xs text-white"
              />
              <input
                value={newRole}
                onChange={(e) => setNewRole(e.target.value)}
                placeholder={fr ? 'Poste ciblé' : 'Target role'}
                className="bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-xs text-white"
              />
            </div>
            <input
              value={newSkills}
              onChange={(e) => setNewSkills(e.target.value)}
              placeholder={fr ? 'Compétences clés (Python, FastAPI, Docker)' : 'Key skills (comma separated)'}
              className="w-full bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-xs text-white"
            />
            <textarea
              value={newSummary}
              onChange={(e) => setNewSummary(e.target.value)}
              rows={2}
              placeholder={fr ? 'Résumé spécifique à cette variante...' : 'Tailored bio for this CV...'}
              className="w-full bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-xs text-white"
            />
            <button
              type="submit"
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 text-xs font-semibold hover:bg-emerald-500/25"
            >
              <Plus className="w-3.5 h-3.5" />
              {fr ? 'Enregistrer la variante' : 'Save CV variant'}
            </button>
          </form>

          {variants.length > 0 && (
            <ul className="space-y-2 pt-2 border-t border-slate-800">
              {variants.map((v) => (
                <li key={v.id} className="flex items-center justify-between gap-2 rounded-xl bg-slate-950/70 border border-slate-800 px-3 py-2">
                  <div className="min-w-0">
                    <p className="text-xs font-semibold text-white truncate">{v.label}</p>
                    <p className="text-[11px] text-slate-400 truncate">
                      {v.target_role || 'Général'} • {v.skills.join(', ')}
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => void handleDeleteVariant(v.id)}
                    className="p-1.5 text-slate-400 hover:text-rose-400"
                    title={fr ? 'Supprimer' : 'Delete'}
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>

        <div className="bg-[#0d1424] border border-slate-800 rounded-2xl p-6 space-y-4">
          <div className="flex items-center gap-2 text-white font-semibold">
            <GitCompare className="w-5 h-5 text-cyan-400" />
            <span>{fr ? 'Adaptation Ciblée & Diff par Offre' : 'Targeted Job CV Tailoring & Diff'}</span>
          </div>

          <div className="space-y-2.5">
            <select
              value={selectedVariantId}
              onChange={(e) => setSelectedVariantId(e.target.value)}
              className="w-full bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-xs text-white"
            >
              <option value="">{fr ? 'Profil principal (par défaut)' : 'Main profile (default)'}</option>
              {variants.map((v) => (
                <option key={v.id} value={v.id}>{v.label}</option>
              ))}
            </select>

            <select
              value={selectedJobId}
              onChange={(e) => setSelectedJobId(e.target.value)}
              className="w-full bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-xs text-white"
            >
              <option value="">{fr ? 'Sélectionner une offre cible...' : 'Select a target job...'}</option>
              {jobs.slice(0, 40).map((j) => (
                <option key={j.id} value={j.id}>{j.title} — {j.company}</option>
              ))}
            </select>

            <button
              type="button"
              onClick={() => void handleTailor()}
              disabled={!selectedJobId}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-cyan-500 text-slate-950 text-xs font-semibold hover:bg-cyan-400 disabled:opacity-50"
            >
              <GitCompare className="w-3.5 h-3.5" />
              {fr ? 'Générer l’adaptation & Diff' : 'Generate tailored diff'}
            </button>
          </div>

          {tailorResult && (
            <div className="rounded-xl bg-slate-950/70 border border-slate-800 p-4 space-y-3 text-xs">
              <p className="font-semibold text-white">
                {tailorResult.job_title} • {tailorResult.company}
              </p>
              <div>
                <span className="text-emerald-400 font-semibold">{fr ? 'Compétences mises en avant : ' : 'Prioritized skills: '}</span>
                <span className="text-slate-300">{tailorResult.prioritized_skills.join(', ')}</span>
              </div>
              {tailorResult.missing_keywords.length > 0 && (
                <div>
                  <span className="text-amber-400 font-semibold">{fr ? 'Mots-clés ATS manquants : ' : 'Missing ATS keywords: '}</span>
                  <span className="text-slate-300">{tailorResult.missing_keywords.join(', ')}</span>
                </div>
              )}
              <div className="space-y-2 pt-2 border-t border-slate-800">
                <p className="text-[11px] uppercase tracking-wider text-slate-400 font-semibold">
                  {fr ? 'Diff (Avant → Après)' : 'Diff (Before → After)'}
                </p>
                {tailorResult.diff.map((d) => (
                  <div key={d.field} className="rounded-lg bg-slate-900/70 p-2 space-y-1">
                    <span className="font-mono text-cyan-300">{d.field}</span>
                    <p className="text-slate-400 line-through">
                      {Array.isArray(d.before) ? d.before.join(', ') : (d.before || '—')}
                    </p>
                    <p className="text-emerald-300">
                      {Array.isArray(d.after) ? d.after.join(', ') : d.after}
                    </p>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
