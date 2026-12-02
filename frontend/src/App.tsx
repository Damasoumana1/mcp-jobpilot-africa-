import React, { useState, useEffect, useRef } from 'react';
import { Navbar } from './components/Navbar';
import { JobsTab } from './components/JobsTab';
import { MatchingTab } from './components/MatchingTab';
import { ApplicationsTab } from './components/ApplicationsTab';
import { InterviewTab } from './components/InterviewTab';
import { ProfileTab } from './components/ProfileTab';
import { RecruiterTab } from './components/RecruiterTab';
import { CoverLetterModal } from './components/CoverLetterModal';
import { NewJobModal } from './components/NewJobModal';
import { CopilotChat } from './components/CopilotChat';
import { CandidateManager } from './components/CandidateManager';
import { ApplicationPackModal } from './components/ApplicationPackModal';
import { ResumeParserModal } from './components/ResumeParserModal';
import { AuthModal } from './components/AuthModal';
import { AccountSettingsModal } from './components/AccountSettingsModal';
import { LearningPlanModal } from './components/LearningPlanModal';
import { JobAlertsModal } from './components/JobAlertsModal';
import type { Job, Candidate, Application, ApplicationUpdate, CoverLetterResponse } from './types';
import { CheckCircle2, AlertCircle, Bot, WifiOff, Download } from 'lucide-react';
import { useLanguage } from './i18n/LanguageContext';

const normalizeCandidate = (data: Candidate): Candidate => ({
  ...data, name: data.full_name || data.name, email: data.email || '',
  skills: data.skills || [], bio: data.summary || '',
});

const normalizeJob = (job: Job): Job => ({
  ...job, location: job.location || job.country || 'Afrique',
  remote: job.remote ?? job.remote_allowed ?? false,
  required_skills: job.required_skills || job.skills || [], nice_to_have: job.nice_to_have || [],
});

export const App: React.FC = () => {
  const { lang } = useLanguage();
  const [activeTab, setActiveTab] = useState<string>('jobs');
  const [jobs, setJobs] = useState<Job[]>([]);
  const [candidate, setCandidate] = useState<Candidate | null>(null);
  const [candidates, setCandidates] = useState<Candidate[]>([]);
  const [selectedCandidateId, setSelectedCandidateId] = useState(() => localStorage.getItem('jobpilot_candidate') || '');
  const [revision, setRevision] = useState(0);
  const [loadError, setLoadError] = useState('');
  const [loading, setLoading] = useState(true);
  const [applications, setApplications] = useState<Application[]>([]);
  const [authUser, setAuthUser] = useState<{ id: string; email: string; full_name: string; candidate_id: string | null } | null>(null);
  const [isAuthOpen, setIsAuthOpen] = useState(false);
  const [isAccountOpen, setIsAccountOpen] = useState(false);


  const activeCandidateRef = useRef(candidate?.id);

  // Modals & Chat
  const [isNewJobOpen, setIsNewJobOpen] = useState(false);
  const [packJobId, setPackJobId] = useState<string | null>(null);
  const [isResumeParserOpen, setIsResumeParserOpen] = useState(false);
  const [isLearningPlanOpen, setIsLearningPlanOpen] = useState(false);
  const [learningPlanJobId, setLearningPlanJobId] = useState<string | null>(null);
  const [isAlertsOpen, setIsAlertsOpen] = useState(false);
  const [coverLetterData, setCoverLetterData] = useState<CoverLetterResponse | null>(null);
  const [isCopilotOpen, setIsCopilotOpen] = useState(false);
  const [preselectedJobIdForMatching, setPreselectedJobIdForMatching] = useState<string | null>(null);
  const [isOnline, setIsOnline] = useState(() => (typeof navigator !== 'undefined' ? navigator.onLine : true));
  const [installPrompt, setInstallPrompt] = useState<{ prompt: () => Promise<void>; userChoice: Promise<{ outcome: string }> } | null>(null);

  useEffect(() => {
    const goOnline = () => setIsOnline(true);
    const goOffline = () => setIsOnline(false);
    const handleBeforeInstall = (event: Event) => {
      event.preventDefault();
      setInstallPrompt(event as unknown as { prompt: () => Promise<void>; userChoice: Promise<{ outcome: string }> });
    };
    window.addEventListener('online', goOnline);
    window.addEventListener('offline', goOffline);
    window.addEventListener('beforeinstallprompt', handleBeforeInstall);
    return () => {
      window.removeEventListener('online', goOnline);
      window.removeEventListener('offline', goOffline);
      window.removeEventListener('beforeinstallprompt', handleBeforeInstall);
    };
  }, []);

  // Toast
  const [toast, setToast] = useState<{ message: string; type: 'success' | 'error' } | null>(null);

  const showToast = (message: string, type: 'success' | 'error' = 'success') => {
    setToast({ message, type });
    setTimeout(() => setToast(null), 3500);
  };

  const fetchData = () => setRevision(value => value + 1);
  useEffect(() => {
    fetch('/api/auth/me')
      .then(async (response) => {
        if (!response.ok) return null;
        return response.json();
      })
      .then((user) => setAuthUser(user))
      .catch(() => setAuthUser(null));
  }, []);

  const clearAuthenticatedState = () => {
    setAuthUser(null);
    setCandidate(null);
    setCandidates([]);
    setApplications([]);
    setSelectedCandidateId('');
    localStorage.removeItem('jobpilot_candidate');
    setIsAccountOpen(false);
  };

  const handleLogout = async () => {
    await fetch('/api/auth/logout', { method: 'POST' });
    clearAuthenticatedState();
  };
  const refreshJobs = async () => {
    const response = await fetch('/api/jobs');
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const data: Job[] = await response.json();
    setJobs(data.map(normalizeJob));
  };
  const selectCandidate = (id: string) => {
    setPackJobId(null);
    activeCandidateRef.current = undefined;
    localStorage.setItem('jobpilot_candidate', id);
    setSelectedCandidateId(id);
    setCandidate(null);
    setApplications([]);
    setCoverLetterData(null);
    setIsResumeParserOpen(false);
    setIsCopilotOpen(false);
  };

  useEffect(() => {
    const controller = new AbortController();
    const read = async (url: string) => {
      const response = await fetch(url, { signal: controller.signal });
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      return response.json();
    };
    setLoading(true);
    setLoadError('');
    (async () => {
      try {
        const [rawJobs, rawCandidates] = await Promise.all([read('/api/jobs'), read('/api/candidates')]);
        const profiles: Candidate[] = rawCandidates.map(normalizeCandidate);
        const active = profiles.find(profile => profile.id === selectedCandidateId) || profiles[0] || null;
        const apps = active ? await read(`/api/applications?candidate_id=${encodeURIComponent(active.id)}`) : [];
        if (controller.signal.aborted) return;
        setJobs(rawJobs.map(normalizeJob));
        setCandidates(profiles);
        setCandidate(active);
        activeCandidateRef.current = active?.id;
        setApplications(apps);
        if (active) localStorage.setItem('jobpilot_candidate', active.id);
      } catch (error) {
        if (!controller.signal.aborted) setLoadError(error instanceof Error ? error.message : 'Erreur');
      } finally {
        if (!controller.signal.aborted) setLoading(false);
      }
    })();
    return () => controller.abort();
  }, [selectedCandidateId, revision]);

  // Actions
  const handleJobCreated = (newJob: Job) => {
    setJobs((prev) => [newJob, ...prev]);
    showToast(`L'offre "${newJob.title}" chez ${newJob.company} a été publiée avec succès !`);
  };

  const handleApplyJob = async (jobId: string) => {
    if (!candidate) return;
    try {
      const res = await fetch('/api/applications', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          job_id: jobId,
          candidate_id: candidate.id,
          status: 'applied',
          notes: 'Postulé depuis l’interface Web JobPilot Africa',
        }),
      });

      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.error || 'Erreur lors de la postulation');
      }

      const newApp = await res.json();
      if (activeCandidateRef.current !== candidate.id) return;
      setApplications((prev) => [newApp, ...prev]);
      showToast(lang === 'fr'
        ? 'Suivi enregistré dans JobPilot. Finalisez votre candidature auprès de l’employeur.'
        : 'Tracking saved in JobPilot. Complete your application with the employer.');
    } catch (err: any) {
      showToast(err.message || 'Erreur de postulation', 'error');
    }
  };

  const handleTrackFromPack = async (jobId: string): Promise<Application> => {
    if (!candidate) throw new Error(lang === 'fr' ? 'Aucun profil actif.' : 'No active profile.');
    const existing = applications.find(application => application.job_id === jobId);
    if (existing) return existing;

    const response = await fetch('/api/applications/save', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ candidate_id: candidate.id, job_id: jobId }),
    });
    if (!response.ok) {
      const body = await response.json().catch(() => ({}));
      throw new Error(body.error || (lang === 'fr' ? 'Impossible d’ajouter cette offre au suivi.' : 'Unable to add this job to tracking.'));
    }

    const created: Application = await response.json();
    const job = jobs.find(item => item.id === jobId);
    const tracked = { ...created, job_title: job?.title, company: job?.company };
    if (activeCandidateRef.current === candidate.id) {
      setApplications(previous => previous.some(application => application.job_id === jobId)
        ? previous
        : [tracked, ...previous]);
      fetchData();
    }
    return tracked;
  };

  const handleApplicationUpdate = async (applicationId: string, changes: ApplicationUpdate) => {
    const requestCandidateId = candidate?.id;
    const res = await fetch(`/api/applications/${applicationId}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(changes),
    });

    if (!res.ok) {
      throw new Error(lang === 'fr' ? 'Enregistrement impossible. Réessayez.' : 'Unable to save. Please retry.');
    }

    const updated: Application = await res.json();
    if (activeCandidateRef.current !== requestCandidateId) return;
    setApplications((prev) =>
      prev.map((app) => (app.id === applicationId ? { ...app, ...updated } : app))
    );
  };

  const handleGenerateCoverLetter = async (jobId: string) => {
    if (!candidate) return;
    showToast('Génération de la lettre & pitch IA en cours...', 'success');
    try {
      const res = await fetch('/api/applications/cover-letter', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          job_id: jobId,
          candidate_id: candidate.id,
          language: lang,
        }),
      });

      if (!res.ok) {
        throw new Error('Impossible de générer la lettre pour cette offre');
      }

      const letterData: CoverLetterResponse = await res.json();
      if (activeCandidateRef.current !== candidate.id) return;
      setCoverLetterData(letterData);
    } catch (err: any) {
      showToast(err.message || 'Erreur lors de la génération', 'error');
    }
  };

  const handleMatchJob = (jobId: string) => {
    setPreselectedJobIdForMatching(jobId);
    setActiveTab('matching');
  };

  const appliedJobIds = new Set(applications.map((a) => a.job_id));

  return (
    <div className="min-h-screen flex flex-col bg-[#090d16] text-slate-100 font-sans selection:bg-emerald-500 selection:text-white">
      
      {/* Toast Notification */}
      {toast && (
        <div className="fixed top-5 right-5 z-50 animate-slideDown flex items-center space-x-2.5 px-4 py-3 rounded-xl bg-slate-900 border border-slate-700 shadow-2xl text-xs sm:text-sm">
          {toast.type === 'success' ? (
            <CheckCircle2 className="w-5 h-5 text-emerald-400" />
          ) : (
            <AlertCircle className="w-5 h-5 text-rose-400" />
          )}
          <span className="text-white font-medium">{toast.message}</span>
        </div>
      )}

      {/* Main Navbar */}
      <Navbar
        activeTab={activeTab}
        setActiveTab={setActiveTab}
        openCopilot={() => setIsCopilotOpen(true)}
        applicationsCount={applications.length}
        jobsCount={jobs.length}
        userName={authUser?.full_name}
        onOpenAuth={() => setIsAuthOpen(true)}
        onOpenAccount={() => setIsAccountOpen(true)}
        onOpenAlerts={() => setIsAlertsOpen(true)}
        onLogout={handleLogout}
      />
      <AuthModal
        lang={lang === 'fr' ? 'fr' : 'en'}
        open={isAuthOpen}
        onClose={() => setIsAuthOpen(false)}
        onAuthenticated={(user) => {
          setAuthUser(user);
          fetchData();
        }}
      />
      {authUser && (
        <AccountSettingsModal
          lang={lang === 'fr' ? 'fr' : 'en'}
          open={isAccountOpen}
          user={authUser}
          onClose={() => setIsAccountOpen(false)}
          onUpdated={setAuthUser}
          onSessionExpired={clearAuthenticatedState}
          onDeleted={clearAuthenticatedState}
        />
      )}

      {/* Main Container */}
      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {!isOnline && (
          <div role="status" className="mb-4 flex items-center gap-2.5 rounded-xl border border-amber-500/30 bg-amber-500/10 px-4 py-2.5 text-xs sm:text-sm text-amber-200">
            <WifiOff className="w-4 h-4 text-amber-400 shrink-0" />
            <span>
              {lang === 'fr'
                ? 'Mode hors-ligne actif : les offres récemment consultées restent disponibles en cache.'
                : 'Offline mode active: cached jobs remain available for reading.'}
            </span>
          </div>
        )}
        {installPrompt && (
          <div className="mb-4 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-2.5 text-xs sm:text-sm text-emerald-200">
            <span>
              {lang === 'fr'
                ? 'Installez JobPilot Africa sur votre appareil pour un accès rapide et hors-ligne.'
                : 'Install JobPilot Africa on your device for fast, offline-ready access.'}
            </span>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={async () => {
                  await installPrompt.prompt();
                  await installPrompt.userChoice;
                  setInstallPrompt(null);
                }}
                className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-500 px-3 py-1.5 text-xs font-semibold text-slate-950 hover:bg-emerald-400"
              >
                <Download className="w-3.5 h-3.5" />
                {lang === 'fr' ? 'Installer' : 'Install'}
              </button>
              <button
                type="button"
                onClick={() => setInstallPrompt(null)}
                className="text-xs text-slate-400 hover:text-slate-200"
              >
                {lang === 'fr' ? 'Plus tard' : 'Later'}
              </button>
            </div>
          </div>
        )}
        <CandidateManager candidates={candidates} selectedId={candidate?.id || ''} onSelect={selectCandidate}
          onCreated={(id) => { selectCandidate(id); fetchData(); }} />
        {loadError && <div role="alert" className="my-4 text-rose-300">{lang === 'fr' ? 'Chargement impossible : ' : 'Unable to load: '}{loadError} <button onClick={fetchData}>{lang === 'fr' ? 'Réessayer' : 'Retry'}</button></div>}
        {loading && <p role="status">{lang === 'fr' ? 'Chargement…' : 'Loading…'}</p>}
        {!loading && !loadError && candidate && <React.Fragment key={candidate.id}>
        {activeTab === 'jobs'  && (
          <JobsTab
            candidateId={candidate.id}
            jobs={jobs}
            onOpenNewJobModal={() => setIsNewJobOpen(true)}
            onMatchJob={handleMatchJob}
            onGenerateCoverLetter={handleGenerateCoverLetter}
            onApplyJob={handleApplyJob}
            appliedJobIds={appliedJobIds}
            onJobsImported={refreshJobs}
            onPreparePack={setPackJobId}
          />
        )}

        {activeTab === 'matching' && (
          <MatchingTab
            jobs={jobs}
            candidate={candidate}
            onGenerateCoverLetter={handleGenerateCoverLetter}
            onApplyJob={handleApplyJob}
            onOpenLearningPlan={(jobId) => {
              setLearningPlanJobId(jobId);
              setIsLearningPlanOpen(true);
            }}
            preselectedJobId={preselectedJobIdForMatching}
          />
        )}

        {activeTab === 'applications' && (
          <ApplicationsTab
            applications={applications}
            candidateId={candidate.id}
            onUpdate={handleApplicationUpdate}
            onRefresh={fetchData}
            onGenerateCoverLetter={handleGenerateCoverLetter}
          />
        )}

        {activeTab === 'interview' && <InterviewTab candidateId={candidate.id} jobs={jobs} />}

        {activeTab === 'profile' && (
          <ProfileTab
            candidate={candidate}
            jobs={jobs}
            onExploreJobs={() => setActiveTab('jobs')}
            onOpenResumeParser={() => setIsResumeParserOpen(true)}
          />
        )}

        {activeTab === 'recruiter' && (
          <RecruiterTab
            isAuthenticated={!!authUser}
            onJobPublished={() => void refreshJobs()}
          />
        )}
        </React.Fragment>}
      </main>

      {/* Floating Copilot Button (if closed) */}
      {!isCopilotOpen && (
        <button
          onClick={() => setIsCopilotOpen(true)}
          className="fixed bottom-6 right-6 z-40 flex items-center space-x-2 px-4 py-3 rounded-2xl bg-gradient-to-r from-emerald-500 to-teal-500 hover:from-emerald-400 hover:to-teal-400 text-slate-950 font-bold shadow-2xl shadow-emerald-500/30 transition-all transform hover:scale-105"
        >
          <Bot className="w-5 h-5" />
          <span className="hidden sm:inline">Copilot IA</span>
        </button>
      )}

      {/* Modals & Drawers */}
      {candidate && packJobId && <ApplicationPackModal
        key={`${candidate.id}-${packJobId}-${lang}`}
        candidateId={candidate.id}
        jobId={packJobId}
        trackedApplication={applications.find(application => application.job_id === packJobId)}
        onTrack={handleTrackFromPack}
        onUpdateApplication={handleApplicationUpdate}
        onOpenApplications={() => { setPackJobId(null); setActiveTab('applications'); }}
        onClose={() => setPackJobId(null)}
      />}
      <CoverLetterModal
        data={coverLetterData}
        onClose={() => setCoverLetterData(null)}
      />

      <NewJobModal
        isOpen={isNewJobOpen}
        onClose={() => setIsNewJobOpen(false)}
        onJobCreated={handleJobCreated}
      />

      {candidate && isResumeParserOpen && <ResumeParserModal
        key={candidate.id}
        isOpen={isResumeParserOpen}
        onClose={() => setIsResumeParserOpen(false)}
        candidateId={candidate.id}
        onProfileUpdated={(updated) => {
          if (activeCandidateRef.current !== updated.id) return;
          setCandidate(updated);
          fetchData();
        }}
        showToast={showToast}
      />}

      {candidate && isLearningPlanOpen && (
        <LearningPlanModal
          key={`${candidate.id}-${learningPlanJobId || 'global'}`}
          isOpen={isLearningPlanOpen}
          onClose={() => setIsLearningPlanOpen(false)}
          candidateId={candidate.id}
          jobId={learningPlanJobId}
          onSkillCompleted={(skill) => {
            showToast(
              lang === 'fr'
                ? `Compétence ${skill} ajoutée à votre profil !`
                : `Skill ${skill} added to your profile!`,
              'success'
            );
            fetchData();
          }}
        />
      )}

      {candidate && isAlertsOpen && (
        <JobAlertsModal
          key={candidate.id}
          isOpen={isAlertsOpen}
          onClose={() => setIsAlertsOpen(false)}
          candidateId={candidate.id}
        />
      )}

      {candidate && <CopilotChat
        key={candidate.id}
        candidateId={candidate.id}
        isOpen={isCopilotOpen}
        onClose={() => setIsCopilotOpen(false)}
        candidateName={candidate.name}
      />}

      {/* Footer */}
      <footer className="mt-16 border-t border-slate-800/80 bg-slate-950/60 py-6 text-center text-xs text-slate-500">
        <div className="max-w-7xl mx-auto px-4 flex flex-col sm:flex-row items-center justify-between gap-4">
          <p>© 2026 JobPilot Africa • Model Context Protocol Server & Career Accelerator</p>
          <p className="flex items-center gap-1.5 text-slate-400">
            Propulsé par <span className="text-emerald-400 font-semibold">FastMCP</span> + <span className="text-cyan-400 font-semibold">Starlette</span> + <span className="text-violet-400 font-semibold">React Tailwind</span>
          </p>
        </div>
      </footer>

    </div>
  );
};

export default App;
