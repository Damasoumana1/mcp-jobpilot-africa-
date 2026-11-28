import { useEffect, useRef, useState } from 'react';
import {
  Mic,
  MicOff,
  Volume2,
  VolumeX,
  Sparkles,
  CheckCircle2,
  XCircle,
  HelpCircle,
  ArrowRight,
  History,
  RotateCcw,
  CheckSquare,
  Radio,
  Loader2,
} from 'lucide-react';
import type { Job } from '../types';
import { useLanguage } from '../i18n/LanguageContext';

interface Task {
  task: string;
  priority: string;
  completed: boolean;
}

interface EvaluationResult {
  score: number;
  star_score: number;
  relevance_score: number;
  clarity_score: number;
  star_breakdown: {
    situation: boolean;
    task: boolean;
    action: boolean;
    result: boolean;
  };
  feedback: string;
  strengths: string[];
  improvements: string[];
  model_answer: string;
  simulation_id?: string;
}

interface SimulationItem {
  id: string;
  candidate_id: string;
  job_id: string;
  job_title?: string;
  job_company?: string;
  question: string;
  answer: string;
  score: number;
  star_score: number;
  feedback: string;
  created_at: string;
}

interface Props {
  candidateId: string;
  jobs: Job[];
}

export function InterviewTab({ candidateId, jobs }: Props) {
  const { lang } = useLanguage();
  const fr = lang === 'fr';

  const [activeTab, setActiveTab] = useState<'voice' | 'checklist' | 'history'>('voice');
  const [jobId, setJobId] = useState(jobs[0]?.id || '');
  const [attempt, setAttempt] = useState(0);
  const [questions, setQuestions] = useState<string[]>([]);
  const [currentQuestionIndex, setCurrentQuestionIndex] = useState(0);
  const [checklist, setChecklist] = useState<Task[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  // Audio & Speech states
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [isListening, setIsListening] = useState(false);
  const [recordingSeconds, setRecordingSeconds] = useState(0);
  const recognitionRef = useRef<any>(null);
  const timerRef = useRef<any>(null);

  // Candidate answer and evaluation
  const [answer, setAnswer] = useState('');
  const [evaluating, setEvaluating] = useState(false);
  const [evalError, setEvalError] = useState('');
  const [evaluation, setEvaluation] = useState<EvaluationResult | null>(null);

  // Simulation history
  const [history, setHistory] = useState<SimulationItem[]>([]);
  const [loadingHistory, setLoadingHistory] = useState(false);

  // Storage for checklist
  const storageKey = `jobpilot_checklist:${candidateId}:${jobId}`;
  const [checks, setChecks] = useState<Record<string, boolean>>({});

  const selectedJob = jobs.find((j) => j.id === jobId);

  // Load questions and checklist
  useEffect(() => {
    const controller = new AbortController();
    setQuestions([]);
    setChecklist([]);
    setError('');
    setEvaluation(null);
    setAnswer('');
    try {
      setChecks(JSON.parse(localStorage.getItem(storageKey) || '{}'));
    } catch {
      setChecks({});
    }
    if (!jobId) return () => controller.abort();
    setLoading(true);

    const post = async (path: string) => {
      const response = await fetch(path, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        signal: controller.signal,
        body: JSON.stringify({ candidate_id: candidateId, job_id: jobId, number: 6 }),
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.error || `HTTP ${response.status}`);
      if (!Array.isArray(result)) throw new Error('Invalid response');
      return result;
    };

    Promise.all([post('/api/interview/questions'), post('/api/interview/checklist')])
      .then(([newQuestions, tasks]) => {
        if (!controller.signal.aborted) {
          setQuestions(newQuestions);
          setCurrentQuestionIndex(0);
          setChecklist(tasks);
        }
      })
      .catch((cause) => {
        if (!controller.signal.aborted) setError(cause.message);
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });

    return () => controller.abort();
  }, [candidateId, jobId, storageKey, attempt]);

  // Load simulation history when history tab opens
  const fetchHistory = () => {
    setLoadingHistory(true);
    fetch(`/api/interview/simulations?candidate_id=${encodeURIComponent(candidateId)}`)
      .then((res) => res.json())
      .then((data) => {
        if (Array.isArray(data)) setHistory(data);
      })
      .catch(console.error)
      .finally(() => setLoadingHistory(false));
  };

  useEffect(() => {
    if (activeTab === 'history') {
      fetchHistory();
    }
  }, [activeTab, candidateId]);

  // Clean up speech synthesis & recognition on unmount
  useEffect(() => {
    return () => {
      if (window.speechSynthesis) window.speechSynthesis.cancel();
      if (recognitionRef.current) recognitionRef.current.stop();
      if (timerRef.current) clearInterval(timerRef.current);
    };
  }, []);

  // Text to Speech
  const toggleSpeech = () => {
    if (!window.speechSynthesis) {
      alert(fr ? "Synthèse vocale non supportée par votre navigateur." : "Text-to-speech not supported.");
      return;
    }
    if (isSpeaking) {
      window.speechSynthesis.cancel();
      setIsSpeaking(false);
      return;
    }
    const currentQ = questions[currentQuestionIndex];
    if (!currentQ) return;
    const utterance = new SpeechSynthesisUtterance(currentQ);
    utterance.lang = fr ? 'fr-FR' : 'en-US';
    utterance.onend = () => setIsSpeaking(false);
    utterance.onerror = () => setIsSpeaking(false);
    setIsSpeaking(true);
    window.speechSynthesis.speak(utterance);
  };

  // Speech to Text (Microphone)
  const toggleRecording = () => {
    const SpeechRecognition = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!SpeechRecognition) {
      alert(
        fr
          ? "Reconnaissance vocale non supportée dans ce navigateur. Utilisez Chrome ou Edge, ou tapez votre texte directement."
          : "Speech recognition not supported in this browser. Please use Chrome/Edge or type directly."
      );
      return;
    }

    if (isListening) {
      if (recognitionRef.current) recognitionRef.current.stop();
      setIsListening(false);
      if (timerRef.current) clearInterval(timerRef.current);
      return;
    }

    try {
      const recognition = new SpeechRecognition();
      recognition.continuous = true;
      recognition.interimResults = true;
      recognition.lang = fr ? 'fr-FR' : 'en-US';

      recognition.onresult = (event: any) => {
        let transcript = '';
        for (let i = 0; i < event.results.length; i++) {
          transcript += event.results[i][0].transcript;
        }
        setAnswer(transcript);
      };

      recognition.onerror = (e: any) => {
        console.warn('Speech recognition error:', e);
        setIsListening(false);
        if (timerRef.current) clearInterval(timerRef.current);
      };

      recognition.onend = () => {
        setIsListening(false);
        if (timerRef.current) clearInterval(timerRef.current);
      };

      recognitionRef.current = recognition;
      recognition.start();
      setIsListening(true);
      setRecordingSeconds(0);
      timerRef.current = setInterval(() => {
        setRecordingSeconds((prev) => prev + 1);
      }, 1000);
    } catch (err) {
      console.error(err);
      setIsListening(false);
    }
  };

  // Submit Answer for AI Evaluation
  const handleEvaluate = async () => {
    const currentQ = questions[currentQuestionIndex];
    if (!currentQ || !answer.trim() || !jobId) return;

    if (isListening) toggleRecording();
    if (isSpeaking && window.speechSynthesis) window.speechSynthesis.cancel();

    setEvaluating(true);
    setEvalError('');
    try {
      const res = await fetch('/api/interview/evaluate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          candidate_id: candidateId,
          job_id: jobId,
          question: currentQ,
          answer: answer.trim(),
          language: fr ? 'fr' : 'en',
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
      setEvaluation(data);
    } catch (err: any) {
      setEvalError(err.message || 'Evaluation error');
    } finally {
      setEvaluating(false);
    }
  };

  const insertStarTemplate = () => {
    if (fr) {
      setAnswer(
        (prev) =>
          prev +
          (prev ? '\n' : '') +
          "[Situation] Dans mon précédent projet...\n[Tâche] Mon objectif était de...\n[Action] J'ai personnellement implémenté...\n[Résultat] Grâce à cela, nous avons obtenu..."
      );
    } else {
      setAnswer(
        (prev) =>
          prev +
          (prev ? '\n' : '') +
          "[Situation] In my previous project...\n[Task] My goal was to...\n[Action] I personally implemented...\n[Result] As a result, we achieved..."
      );
    }
  };

  const formatSeconds = (sec: number) => {
    const m = Math.floor(sec / 60);
    const s = sec % 60;
    return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`;
  };

  const getScoreColor = (score: number) => {
    if (score >= 75) return 'text-emerald-400 border-emerald-500/50 bg-emerald-500/10';
    if (score >= 50) return 'text-amber-400 border-amber-500/50 bg-amber-500/10';
    return 'text-rose-400 border-rose-500/50 bg-rose-500/10';
  };

  const currentQ = questions[currentQuestionIndex];

  return (
    <section className="space-y-6">
      {/* Top Selector & Mode Navigation */}
      <div className="rounded-2xl border border-slate-800 bg-[#0d1424] p-5 space-y-4">
        <div className="flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-4">
          <div className="flex-1">
            <label htmlFor="interview-job" className="block text-xs font-semibold uppercase tracking-wider text-slate-400 mb-1.5">
              {fr ? 'Poste Ciblé pour la Simulation' : 'Target Role for Simulation'}
            </label>
            <select
              id="interview-job"
              value={jobId}
              onChange={(e) => setJobId(e.target.value)}
              className="w-full rounded-xl bg-slate-900 border border-slate-700/80 p-3 text-sm text-white focus:outline-none focus:border-emerald-500"
            >
              {!jobs.length && <option value="">{fr ? 'Aucune offre disponible' : 'No jobs available'}</option>}
              {jobs.map((job) => (
                <option key={job.id} value={job.id}>
                  {job.company} — {job.title} ({job.location || job.country || 'Afrique'})
                </option>
              ))}
            </select>
          </div>

          <div className="flex items-center space-x-2 self-end sm:self-auto">
            <button
              disabled={!jobId || loading}
              onClick={() => setAttempt((v) => v + 1)}
              className="rounded-xl border border-slate-700 bg-slate-900 hover:bg-slate-800 text-slate-300 px-3.5 py-3 text-xs font-semibold flex items-center gap-1.5 transition-colors disabled:opacity-50"
            >
              <RotateCcw className="w-3.5 h-3.5" />
              <span>{fr ? 'Actualiser' : 'Refresh'}</span>
            </button>
          </div>
        </div>

        {/* Tab Switcher */}
        <div className="flex items-center space-x-2 pt-2 border-t border-slate-800">
          <button
            onClick={() => setActiveTab('voice')}
            className={`px-4 py-2 rounded-xl text-xs font-bold flex items-center gap-2 transition-all ${
              activeTab === 'voice'
                ? 'bg-gradient-to-r from-emerald-500 to-teal-500 text-slate-950 shadow-md shadow-emerald-500/20'
                : 'bg-slate-900 text-slate-400 hover:text-white border border-slate-800'
            }`}
          >
            <Radio className="w-3.5 h-3.5" />
            <span>{fr ? '🎙️ Simulation Vocale (Audio Mock)' : '🎙️ Audio Mock Studio'}</span>
          </button>
          <button
            onClick={() => setActiveTab('checklist')}
            className={`px-4 py-2 rounded-xl text-xs font-bold flex items-center gap-2 transition-all ${
              activeTab === 'checklist'
                ? 'bg-gradient-to-r from-emerald-500 to-teal-500 text-slate-950 shadow-md shadow-emerald-500/20'
                : 'bg-slate-900 text-slate-400 hover:text-white border border-slate-800'
            }`}
          >
            <CheckSquare className="w-3.5 h-3.5" />
            <span>{fr ? '📋 Questions & Checklist' : '📋 Questions & Checklist'}</span>
          </button>
          <button
            onClick={() => setActiveTab('history')}
            className={`px-4 py-2 rounded-xl text-xs font-bold flex items-center gap-2 transition-all ${
              activeTab === 'history'
                ? 'bg-gradient-to-r from-emerald-500 to-teal-500 text-slate-950 shadow-md shadow-emerald-500/20'
                : 'bg-slate-900 text-slate-400 hover:text-white border border-slate-800'
            }`}
          >
            <History className="w-3.5 h-3.5" />
            <span>{fr ? 'Historique' : 'History'}</span>
          </button>
        </div>
      </div>

      {loading && (
        <div className="p-8 rounded-2xl bg-[#0d1424] border border-slate-800 flex items-center justify-center space-x-3 text-slate-400">
          <Loader2 className="w-5 h-5 animate-spin text-emerald-400" />
          <p className="text-sm">{fr ? 'Génération de la session d’entretien…' : 'Preparing interview session…'}</p>
        </div>
      )}

      {error && (
        <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-300 text-sm">
          {error}
        </div>
      )}

      {/* MODE 1: AUDIO MOCK STUDIO */}
      {!loading && !error && activeTab === 'voice' && (
        <div className="space-y-6 animate-fadeIn">
          {questions.length > 0 ? (
            <>
              {/* Question Card */}
              <div className="p-6 rounded-3xl bg-gradient-to-br from-[#0d1527] to-[#111c34] border border-slate-700/80 shadow-2xl relative overflow-hidden space-y-4">
                <div className="flex items-center justify-between">
                  <div className="flex items-center space-x-2">
                    <span className="text-xs font-mono font-bold px-2.5 py-1 rounded-lg bg-emerald-500/20 text-emerald-300 border border-emerald-500/30">
                      {fr ? `Question ${currentQuestionIndex + 1} / ${questions.length}` : `Question ${currentQuestionIndex + 1} of ${questions.length}`}
                    </span>
                    <span className="text-xs text-slate-400">
                      {selectedJob?.title} • {selectedJob?.company}
                    </span>
                  </div>

                  {/* Read aloud button */}
                  <button
                    onClick={toggleSpeech}
                    className={`px-3 py-1.5 rounded-xl text-xs font-semibold flex items-center gap-1.5 transition-all ${
                      isSpeaking
                        ? 'bg-rose-500/20 text-rose-300 border border-rose-500/40 animate-pulse'
                        : 'bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700'
                    }`}
                  >
                    {isSpeaking ? <VolumeX className="w-3.5 h-3.5" /> : <Volume2 className="w-3.5 h-3.5 text-cyan-400" />}
                    <span>{isSpeaking ? (fr ? 'Arrêter audio' : 'Stop audio') : (fr ? 'Écouter la question' : 'Listen')}</span>
                  </button>
                </div>

                {/* Big Question Prompt */}
                <h3 className="text-xl sm:text-2xl font-bold font-display text-white leading-snug">
                  {currentQ}
                </h3>

                {/* Navigation Pills */}
                <div className="flex items-center justify-between pt-2">
                  <div className="flex gap-1.5">
                    {questions.map((_, idx) => (
                      <button
                        key={idx}
                        onClick={() => {
                          setCurrentQuestionIndex(idx);
                          setEvaluation(null);
                          setAnswer('');
                        }}
                        className={`w-7 h-7 rounded-lg text-xs font-mono font-bold transition-all ${
                          idx === currentQuestionIndex
                            ? 'bg-emerald-500 text-slate-950 font-bold'
                            : 'bg-slate-800/80 text-slate-400 hover:text-white border border-slate-700/60'
                        }`}
                      >
                        {idx + 1}
                      </button>
                    ))}
                  </div>

                  {currentQuestionIndex < questions.length - 1 && (
                    <button
                      onClick={() => {
                        setCurrentQuestionIndex((prev) => prev + 1);
                        setEvaluation(null);
                        setAnswer('');
                      }}
                      className="text-xs text-slate-400 hover:text-white flex items-center gap-1"
                    >
                      <span>{fr ? 'Question suivante' : 'Next question'}</span>
                      <ArrowRight className="w-3.5 h-3.5" />
                    </button>
                  )}
                </div>
              </div>

              {/* Answer Input Area with Microphone */}
              <div className="p-6 rounded-3xl bg-[#0d1424] border border-slate-800 shadow-xl space-y-4">
                <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3">
                  <div className="flex items-center space-x-2">
                    <label className="text-sm font-bold text-white">
                      {fr ? 'Votre Réponse' : 'Your Response'}
                    </label>
                    <span className="text-xs text-slate-500">
                      ({fr ? 'Oralement au micro ou par écrit' : 'Speak or type'})
                    </span>
                  </div>

                  <div className="flex items-center space-x-2">
                    <button
                      onClick={insertStarTemplate}
                      className="px-2.5 py-1 rounded-lg text-xs bg-slate-800 hover:bg-slate-700 text-slate-300 border border-slate-700 transition-colors"
                    >
                      {fr ? '+ Trame STAR' : '+ STAR Outline'}
                    </button>
                    {isListening && (
                      <span className="text-xs font-mono font-bold text-rose-400 px-2 py-0.5 rounded bg-rose-500/10 border border-rose-500/30 flex items-center gap-1.5 animate-pulse">
                        <span className="w-2 h-2 rounded-full bg-rose-500" />
                        {formatSeconds(recordingSeconds)}
                      </span>
                    )}
                  </div>
                </div>

                <div className="relative">
                  <textarea
                    rows={6}
                    value={answer}
                    onChange={(e) => setAnswer(e.target.value)}
                    placeholder={
                      fr
                        ? "Parlez dans le micro ou rédigez votre réponse ici en détaillant votre Situation, la Tâche, vos Actions techniques et les Résultats obtenus..."
                        : "Speak into your microphone or type your response here detailing the Situation, Task, technical Actions and Results..."
                    }
                    className="w-full p-4 pb-14 rounded-2xl bg-slate-900/90 border border-slate-700/80 text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:border-emerald-500 font-sans leading-relaxed resize-y"
                  />

                  {/* Microphone Floating Button */}
                  <div className="absolute bottom-3.5 right-3.5 flex items-center space-x-3">
                    <button
                      onClick={toggleRecording}
                      className={`p-3 rounded-2xl transition-all shadow-lg ${
                        isListening
                          ? 'bg-rose-500 text-white animate-pulse shadow-rose-500/30 ring-4 ring-rose-500/20'
                          : 'bg-emerald-500/20 hover:bg-emerald-500/30 text-emerald-300 border border-emerald-500/40 hover:border-emerald-400'
                      }`}
                      title={isListening ? (fr ? 'Arrêter microphone' : 'Stop recording') : (fr ? 'Parler au microphone' : 'Start voice')}
                    >
                      {isListening ? <MicOff className="w-5 h-5" /> : <Mic className="w-5 h-5 text-emerald-400" />}
                    </button>
                  </div>
                </div>

                {/* Submit Evaluation Button */}
                <div className="flex flex-col sm:flex-row items-center justify-between gap-3 pt-2">
                  <p className="text-xs text-slate-500">
                    {fr
                      ? 'L’évaluation IA analyse la présence des composantes STAR, la pertinence par rapport au poste et la clarté.'
                      : 'AI evaluation assesses STAR structure, technical role relevance and communication clarity.'}
                  </p>
                  <button
                    onClick={handleEvaluate}
                    disabled={evaluating || !answer.trim()}
                    className="w-full sm:w-auto px-6 py-3 bg-gradient-to-r from-emerald-500 to-teal-500 hover:from-emerald-400 hover:to-teal-400 text-slate-950 font-bold rounded-xl text-sm shadow-lg shadow-emerald-500/20 transition-all disabled:opacity-50 flex items-center justify-center gap-2 shrink-0"
                  >
                    {evaluating ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
                    <span>{evaluating ? (fr ? 'Évaluation en cours…' : 'Evaluating…') : (fr ? 'Évaluer ma réponse IA' : 'Evaluate Response')}</span>
                  </button>
                </div>

                {evalError && (
                  <div className="p-3.5 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs">
                    {evalError}
                  </div>
                )}
              </div>

              {/* Evaluation Results Card */}
              {evaluation && (
                <div className="p-6 sm:p-8 rounded-3xl bg-gradient-to-br from-[#0d1424] via-[#101930] to-[#0d1424] border border-slate-700/80 shadow-2xl space-y-6 animate-fadeIn">
                  <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-6 pb-6 border-b border-slate-800">
                    <div className="flex items-center space-x-5">
                      <div
                        className={`w-20 h-20 rounded-2xl border-2 flex flex-col items-center justify-center font-display shadow-xl ${getScoreColor(
                          evaluation.score
                        )}`}
                      >
                        <span className="text-2xl sm:text-3xl font-extrabold">{evaluation.score}%</span>
                        <span className="text-[9px] uppercase font-bold tracking-wider">{fr ? 'Global' : 'Overall'}</span>
                      </div>
                      <div>
                        <div className="text-xs font-semibold text-emerald-400 uppercase tracking-wider mb-1">
                          {fr ? 'Analyse Structurée STAR' : 'STAR Analysis Report'}
                        </div>
                        <h4 className="text-lg font-bold text-white">
                          {evaluation.score >= 75
                            ? fr ? 'Réponse Solide & Bien Articulée 🎉' : 'Strong & Well-Articulated Answer 🎉'
                            : evaluation.score >= 50
                            ? fr ? 'Bonne Base à Structurer 👍' : 'Good Base, Needs Structure 👍'
                            : fr ? 'À Développer avec la Méthode STAR 💡' : 'Expand with STAR Methodology 💡'}
                        </h4>
                        <p className="text-xs text-slate-400 mt-1">{evaluation.feedback}</p>
                      </div>
                    </div>

                    {/* Sub-Scores */}
                    <div className="grid grid-cols-3 gap-3 w-full sm:w-auto">
                      <div className="p-3 rounded-xl bg-slate-900 border border-slate-800 text-center">
                        <div className="text-xs text-slate-400">{fr ? 'STAR' : 'STAR'}</div>
                        <div className="text-base font-bold text-white mt-0.5">{evaluation.star_score}%</div>
                      </div>
                      <div className="p-3 rounded-xl bg-slate-900 border border-slate-800 text-center">
                        <div className="text-xs text-slate-400">{fr ? 'Pertinence' : 'Relevance'}</div>
                        <div className="text-base font-bold text-white mt-0.5">{evaluation.relevance_score}%</div>
                      </div>
                      <div className="p-3 rounded-xl bg-slate-900 border border-slate-800 text-center">
                        <div className="text-xs text-slate-400">{fr ? 'Clarté' : 'Clarity'}</div>
                        <div className="text-base font-bold text-white mt-0.5">{evaluation.clarity_score}%</div>
                      </div>
                    </div>
                  </div>

                  {/* STAR Breakdown Chips */}
                  <div className="space-y-2">
                    <label className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                      {fr ? 'Composantes Méthode STAR Détectées' : 'Detected STAR Elements'}
                    </label>
                    <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                      {(['situation', 'task', 'action', 'result'] as const).map((dim) => {
                        const detected = evaluation.star_breakdown[dim];
                        const labels = {
                          situation: fr ? 'Situation (Contexte)' : 'Situation (Context)',
                          task: fr ? 'Tâche (Défi/Mission)' : 'Task (Challenge/Goal)',
                          action: fr ? 'Action (Technique)' : 'Action (Implementation)',
                          result: fr ? 'Résultat (Impact/ROI)' : 'Result (Impact/Outcome)',
                        };
                        return (
                          <div
                            key={dim}
                            className={`p-3 rounded-xl border flex items-center space-x-2.5 text-xs font-semibold ${
                              detected
                                ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-300'
                                : 'bg-slate-900 border-slate-800 text-slate-500'
                            }`}
                          >
                            {detected ? (
                              <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
                            ) : (
                              <XCircle className="w-4 h-4 text-slate-600 shrink-0" />
                            )}
                            <span className="truncate">{labels[dim]}</span>
                          </div>
                        );
                      })}
                    </div>
                  </div>

                  {/* Strengths & Improvements */}
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    {evaluation.strengths.length > 0 && (
                      <div className="p-4 rounded-2xl bg-emerald-500/5 border border-emerald-500/20 space-y-2">
                        <h5 className="text-xs font-bold text-emerald-400 uppercase tracking-wider flex items-center gap-1.5">
                          <CheckCircle2 className="w-4 h-4" />
                          <span>{fr ? 'Points Forts' : 'Strengths'}</span>
                        </h5>
                        <ul className="text-xs text-slate-300 space-y-1.5 list-disc list-inside">
                          {evaluation.strengths.map((s, idx) => (
                            <li key={idx}>{s}</li>
                          ))}
                        </ul>
                      </div>
                    )}

                    {evaluation.improvements.length > 0 && (
                      <div className="p-4 rounded-2xl bg-amber-500/5 border border-amber-500/20 space-y-2">
                        <h5 className="text-xs font-bold text-amber-400 uppercase tracking-wider flex items-center gap-1.5">
                          <HelpCircle className="w-4 h-4" />
                          <span>{fr ? 'Axes d’Amélioration' : 'Actionable Improvements'}</span>
                        </h5>
                        <ul className="text-xs text-slate-300 space-y-1.5 list-disc list-inside">
                          {evaluation.improvements.map((imp, idx) => (
                            <li key={idx}>{imp}</li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </div>

                  {/* Model Answer */}
                  {evaluation.model_answer && (
                    <div className="p-5 rounded-2xl bg-slate-900 border border-slate-800 space-y-2">
                      <div className="flex items-center space-x-2 text-cyan-400 font-bold text-xs uppercase tracking-wider">
                        <Sparkles className="w-4 h-4" />
                        <span>{fr ? 'Exemple de Réponse Idéale (Trame STAR)' : 'Exemplary STAR Model Answer'}</span>
                      </div>
                      <pre className="text-xs text-slate-300 font-sans whitespace-pre-wrap leading-relaxed bg-[#0b1220] p-4 rounded-xl border border-slate-800">
                        {evaluation.model_answer}
                      </pre>
                    </div>
                  )}
                </div>
              )}
            </>
          ) : (
            <div className="p-8 text-center text-slate-400">
              {fr ? 'Aucune question disponible pour ce poste.' : 'No questions available for this role.'}
            </div>
          )}
        </div>
      )}

      {/* MODE 2: CLASSIC CHECKLIST & QUESTIONS */}
      {!loading && !error && activeTab === 'checklist' && (
        <div className="space-y-6 animate-fadeIn">
          <h2 className="text-xl font-bold text-white">{fr ? 'Questions d’entretien' : 'Interview questions'}</h2>
          <p className="text-sm text-slate-400">
            {fr ? 'Questions sélectionnées pour le profil et l’offre :' : 'Targeted questions tailored to profile and job requirements:'}
          </p>
          <ol className="space-y-3">
            {questions.map((question, index) => (
              <li key={question} className="rounded-xl border border-slate-800 bg-[#0d1424] p-4 text-slate-200 text-sm">
                <span className="font-bold text-emerald-400 mr-2">{index + 1}.</span> {question}
              </li>
            ))}
          </ol>

          <h2 className="text-xl font-bold text-white pt-4">{fr ? 'Checklist de préparation' : 'Preparation checklist'}</h2>
          <p className="text-sm text-slate-400">
            {fr
              ? 'Progression conservée sur ce navigateur pour ce profil et cette offre.'
              : 'Progress saved in this browser for this profile and job.'}
          </p>
          <div className="space-y-3">
            {checklist.map((item) => (
              <label
                key={item.task}
                className="flex items-center gap-3 rounded-xl border border-slate-800 bg-[#0d1424] p-4 cursor-pointer hover:border-slate-700 transition-colors"
              >
                <input
                  type="checkbox"
                  checked={checks[item.task] ?? item.completed}
                  onChange={(event) => {
                    const next = { ...checks, [item.task]: event.target.checked };
                    setChecks(next);
                    localStorage.setItem(storageKey, JSON.stringify(next));
                  }}
                  className="w-4 h-4 rounded text-emerald-500 focus:ring-emerald-500 bg-slate-900 border-slate-700"
                />
                <span className="text-sm text-slate-200">
                  {item.task}{' '}
                  <span className="text-xs text-slate-400 font-mono">({item.priority})</span>
                </span>
              </label>
            ))}
          </div>
        </div>
      )}

      {/* MODE 3: HISTORY */}
      {!loading && activeTab === 'history' && (
        <div className="space-y-4 animate-fadeIn">
          <div className="flex items-center justify-between">
            <h3 className="text-base font-bold text-white flex items-center gap-2">
              <History className="w-5 h-5 text-emerald-400" />
              <span>{fr ? 'Historique des Simulations Passées' : 'Past Simulation History'}</span>
            </h3>
            <button
              onClick={fetchHistory}
              className="text-xs text-slate-400 hover:text-white"
            >
              {fr ? 'Actualiser' : 'Refresh'}
            </button>
          </div>

          {loadingHistory && (
            <div className="py-12 flex justify-center text-slate-400">
              <Loader2 className="w-6 h-6 animate-spin text-emerald-400" />
            </div>
          )}

          {!loadingHistory && history.length === 0 && (
            <div className="p-8 rounded-2xl bg-[#0d1424] border border-slate-800 text-center text-slate-400 text-sm">
              {fr
                ? 'Aucune simulation enregistrée pour ce candidat. Lancez votre première simulation vocale ci-dessus !'
                : 'No simulations recorded yet. Launch your first voice simulation above!'}
            </div>
          )}

          {!loadingHistory && history.length > 0 && (
            <div className="space-y-3">
              {history.map((sim) => (
                <div
                  key={sim.id}
                  className="p-5 rounded-2xl border border-slate-800 bg-[#0d1424] space-y-3 hover:border-slate-700 transition-colors"
                >
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                    <div>
                      <span className="text-xs text-emerald-400 font-semibold uppercase">
                        {sim.job_company || 'Offre Tech'} • {sim.job_title || ''}
                      </span>
                      <h4 className="text-sm font-bold text-white mt-0.5">{sim.question}</h4>
                    </div>
                    <div className="flex items-center space-x-2 shrink-0">
                      <span
                        className={`px-3 py-1 rounded-xl text-xs font-bold border font-mono ${getScoreColor(
                          sim.score
                        )}`}
                      >
                        {sim.score}%
                      </span>
                      <span className="text-[10px] text-slate-500 font-mono">
                        {sim.created_at.split('T')[0]}
                      </span>
                    </div>
                  </div>

                  <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800 text-xs text-slate-300">
                    <span className="font-semibold text-slate-400">{fr ? 'Réponse : ' : 'Answer: '}</span>
                    {sim.answer}
                  </div>

                  {sim.feedback && (
                    <p className="text-xs text-slate-400 italic">
                      💡 {sim.feedback}
                    </p>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </section>
  );
}
