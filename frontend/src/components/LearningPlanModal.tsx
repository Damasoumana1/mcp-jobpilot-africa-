import React, { useEffect, useState } from 'react';
import { X, GraduationCap, CheckCircle2, ExternalLink, Calendar, BookOpen, Sparkles, Loader2 } from 'lucide-react';
import { useLanguage } from '../i18n/LanguageContext';

interface LearningResource {
  title: string;
  url: string;
  provider: string;
  type: string;
  is_free: boolean;
  description: string;
}

interface Milestone {
  week: number;
  title: string;
  description: string;
  skills: string[];
  tasks: string[];
}

interface SkillDetail {
  skill: string;
  category: string;
  priority: string;
  estimated_weeks: number;
  project_idea: string;
  resources: LearningResource[];
}

interface LearningPlanData {
  candidate_id: string;
  job_id: string | null;
  target_role: string;
  target_company: string | null;
  missing_skills: string[];
  skills_detail: SkillDetail[];
  milestones: Milestone[];
  summary: string;
}

interface Props {
  isOpen: boolean;
  onClose: () => void;
  candidateId: string;
  jobId?: string | null;
  onSkillCompleted?: (skill: string) => void;
}

export const LearningPlanModal: React.FC<Props> = ({
  isOpen,
  onClose,
  candidateId,
  jobId,
  onSkillCompleted,
}) => {
  const { lang } = useLanguage();
  const fr = lang === 'fr';

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [plan, setPlan] = useState<LearningPlanData | null>(null);
  const [completedSkills, setCompletedSkills] = useState<Record<string, boolean>>({});
  const [completingSkill, setCompletingSkill] = useState<string | null>(null);

  useEffect(() => {
    if (!isOpen) return;
    setLoading(true);
    setError(null);

    fetch('/api/learning/plan', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        candidate_id: candidateId,
        job_id: jobId || null,
        language: fr ? 'fr' : 'en',
      }),
    })
      .then((res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return res.json();
      })
      .then((data) => {
        setPlan(data);
      })
      .catch((err) => {
        setError(err.message || 'Error loading learning plan');
      })
      .finally(() => {
        setLoading(false);
      });
  }, [isOpen, candidateId, jobId, fr]);

  const handleCompleteSkill = async (skillName: string) => {
    setCompletingSkill(skillName);
    try {
      const res = await fetch('/api/learning/complete-skill', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          candidate_id: candidateId,
          skill_name: skillName,
          level: 'Intermediate',
        }),
      });
      if (res.ok) {
        setCompletedSkills((prev) => ({ ...prev, [skillName]: true }));
        onSkillCompleted?.(skillName);
      }
    } catch (e) {
      console.error(e);
    } finally {
      setCompletingSkill(null);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-sm animate-fadeIn">
      <div className="relative w-full max-w-4xl max-h-[90vh] flex flex-col bg-[#0b1220] border border-slate-700/80 rounded-2xl shadow-2xl overflow-hidden">
        {/* Header */}
        <div className="flex items-center justify-between p-6 border-b border-slate-800 bg-[#0d1527]">
          <div className="flex items-center space-x-3">
            <div className="p-2.5 rounded-xl bg-amber-500/10 border border-amber-500/30 text-amber-400">
              <GraduationCap className="w-6 h-6" />
            </div>
            <div>
              <h2 className="text-xl font-bold text-white flex items-center gap-2">
                <span>{fr ? 'Plan d’Apprentissage Personnalisé' : 'Personalized Learning Plan'}</span>
                <span className="text-xs px-2 py-0.5 rounded-full bg-amber-500/20 text-amber-300 border border-amber-500/30">
                  {fr ? '100% Gratuit' : '100% Free'}
                </span>
              </h2>
              <p className="text-xs text-slate-400 mt-0.5">
                {plan ? `${plan.target_role} ${plan.target_company ? `• ${plan.target_company}` : ''}` : 'Chargement...'}
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-2 rounded-xl text-slate-400 hover:text-white hover:bg-slate-800 transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Content */}
        <div className="flex-1 overflow-y-auto p-6 space-y-6">
          {loading && (
            <div className="py-20 flex flex-col items-center justify-center space-y-3 text-slate-400">
              <Loader2 className="w-8 h-8 animate-spin text-amber-400" />
              <p className="text-sm">{fr ? 'Génération de votre plan d’action personnalisé…' : 'Generating your personalized roadmap…'}</p>
            </div>
          )}

          {error && (
            <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-400 text-sm">
              {error}
            </div>
          )}

          {!loading && plan && (
            <>
              {/* Summary Banner */}
              <div className="p-4 sm:p-5 rounded-2xl bg-gradient-to-r from-amber-500/10 via-slate-900 to-slate-900 border border-amber-500/20 flex items-start gap-3">
                <Sparkles className="w-5 h-5 text-amber-400 shrink-0 mt-0.5" />
                <p className="text-sm text-slate-300 leading-relaxed">{plan.summary}</p>
              </div>

              {/* Milestones Roadmap */}
              <div className="space-y-3">
                <h3 className="text-sm font-bold uppercase tracking-wider text-slate-400 flex items-center gap-2">
                  <Calendar className="w-4 h-4 text-emerald-400" />
                  <span>{fr ? 'Feuille de Route en 4 Semaines' : '4-Week Milestone Roadmap'}</span>
                </h3>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {plan.milestones.map((m) => (
                    <div
                      key={m.week}
                      className="p-4 rounded-xl border border-slate-800 bg-[#0d1424] space-y-2 hover:border-slate-700 transition-colors"
                    >
                      <div className="flex items-center justify-between">
                        <span className="text-xs font-mono font-bold text-emerald-400 px-2 py-0.5 rounded bg-emerald-500/10 border border-emerald-500/20">
                          {fr ? `Semaine ${m.week}` : `Week ${m.week}`}
                        </span>
                        <span className="text-xs font-semibold text-slate-300">{m.title}</span>
                      </div>
                      <p className="text-xs text-slate-400">{m.description}</p>
                      <ul className="text-xs text-slate-300 space-y-1 pt-1 list-disc list-inside">
                        {m.tasks.map((task, i) => (
                          <li key={i} className="text-slate-400 truncate">
                            <span className="text-slate-300">{task}</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  ))}
                </div>
              </div>

              {/* Skills to Bridge & Free Resources */}
              <div className="space-y-4">
                <h3 className="text-sm font-bold uppercase tracking-wider text-slate-400 flex items-center gap-2">
                  <BookOpen className="w-4 h-4 text-cyan-400" />
                  <span>{fr ? 'Ressources Gratuites & Projets Pratiques' : 'Curated Free Resources & Projects'}</span>
                </h3>

                <div className="space-y-4">
                  {plan.skills_detail.map((s) => {
                    const isDone = completedSkills[s.skill];
                    return (
                      <div
                        key={s.skill}
                        className={`p-5 rounded-2xl border transition-all ${
                          isDone
                            ? 'bg-emerald-500/5 border-emerald-500/30'
                            : 'bg-[#0d1424] border-slate-800'
                        }`}
                      >
                        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-3 border-b border-slate-800/80">
                          <div className="flex items-center space-x-3">
                            <span className="text-base font-bold text-white font-mono">{s.skill}</span>
                            <span className="text-[10px] px-2 py-0.5 rounded font-mono uppercase bg-slate-800 text-slate-300 border border-slate-700">
                              {s.category}
                            </span>
                            <span
                              className={`text-[10px] px-2 py-0.5 rounded font-bold uppercase ${
                                s.priority === 'critical'
                                  ? 'bg-rose-500/10 text-rose-300 border border-rose-500/30'
                                  : 'bg-amber-500/10 text-amber-300 border border-amber-500/30'
                              }`}
                            >
                              {s.priority}
                            </span>
                          </div>

                          <button
                            onClick={() => handleCompleteSkill(s.skill)}
                            disabled={isDone || completingSkill === s.skill}
                            className={`px-3 py-1.5 rounded-xl text-xs font-bold flex items-center gap-1.5 transition-all self-start sm:self-auto ${
                              isDone
                                ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/40 cursor-default'
                                : 'bg-emerald-500 hover:bg-emerald-400 text-slate-950 shadow-md shadow-emerald-500/20'
                            }`}
                          >
                            {isDone ? (
                              <>
                                <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                                <span>{fr ? 'Compétence Acquise ✓' : 'Skill Acquired ✓'}</span>
                              </>
                            ) : completingSkill === s.skill ? (
                              <Loader2 className="w-4 h-4 animate-spin" />
                            ) : (
                              <>
                                <CheckCircle2 className="w-4 h-4" />
                                <span>{fr ? 'Marquer comme acquise' : 'Mark as acquired'}</span>
                              </>
                            )}
                          </button>
                        </div>

                        {/* Project Idea */}
                        <div className="mt-3 p-3 rounded-xl bg-slate-900/60 border border-slate-800 text-xs">
                          <span className="font-semibold text-amber-400">
                            {fr ? '💡 Projet Pratique Recommandé : ' : '💡 Practical Project Idea: '}
                          </span>
                          <span className="text-slate-300">{s.project_idea}</span>
                        </div>

                        {/* Resource Links */}
                        <div className="mt-3 flex flex-wrap gap-2">
                          {s.resources.map((res, i) => (
                            <a
                              key={i}
                              href={res.url}
                              target="_blank"
                              rel="noreferrer"
                              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-700/80 hover:border-cyan-500/50 text-xs text-slate-300 hover:text-cyan-300 transition-colors group"
                            >
                              <span>{res.title}</span>
                              <span className="text-[10px] text-slate-500 font-mono">({res.provider})</span>
                              <ExternalLink className="w-3 h-3 text-slate-500 group-hover:text-cyan-400" />
                            </a>
                          ))}
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            </>
          )}
        </div>

        {/* Footer */}
        <div className="p-4 border-t border-slate-800 bg-[#0d1527] flex justify-end">
          <button
            onClick={onClose}
            className="px-5 py-2 rounded-xl text-sm font-semibold bg-slate-800 hover:bg-slate-700 text-white transition-colors"
          >
            {fr ? 'Fermer' : 'Close'}
          </button>
        </div>
      </div>
    </div>
  );
};
