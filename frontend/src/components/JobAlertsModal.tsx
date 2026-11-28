import React, { useEffect, useState } from 'react';
import { X, Bell, Send, CheckCircle2, AlertCircle, MessageSquare, Loader2, Sparkles } from 'lucide-react';
import { useLanguage } from '../i18n/LanguageContext';

interface AlertPreferences {
  country?: string | null;
  region?: string | null;
  remote_only: boolean;
  min_match_score: number;
  frequency: string;
  enabled: boolean;
}

interface MessagingSubscription {
  provider: 'telegram' | 'whatsapp';
  external_id: string;
  enabled: boolean;
  created_at: string;
}

interface Props {
  isOpen: boolean;
  onClose: () => void;
  candidateId: string;
}

export const JobAlertsModal: React.FC<Props> = ({ isOpen, onClose, candidateId }) => {
  const { lang } = useLanguage();
  const fr = lang === 'fr';

  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [runningAlerts, setRunningAlerts] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const [prefs, setPrefs] = useState<AlertPreferences>({
    remote_only: false,
    min_match_score: 50,
    frequency: 'daily',
    enabled: true,
  });

  const [subscriptions, setSubscriptions] = useState<MessagingSubscription[]>([]);
  const [provider, setProvider] = useState<'telegram' | 'whatsapp'>('whatsapp');
  const [externalId, setExternalId] = useState('');
  const [linking, setLinking] = useState(false);

  useEffect(() => {
    if (!isOpen) return;
    setLoading(true);
    setError(null);
    setMessage(null);

    Promise.all([
      fetch(`/api/job-alerts/preferences?candidate_id=${encodeURIComponent(candidateId)}`)
        .then((r) => r.json())
        .catch(() => null),
      fetch(`/api/messaging/subscriptions?candidate_id=${encodeURIComponent(candidateId)}`)
        .then((r) => r.json())
        .catch(() => []),
    ])
      .then(([prefData, subData]) => {
        if (prefData && !prefData.error) {
          setPrefs({
            country: prefData.country,
            region: prefData.region,
            remote_only: Boolean(prefData.remote_only),
            min_match_score: prefData.min_match_score || 50,
            frequency: prefData.frequency || 'daily',
            enabled: Boolean(prefData.enabled),
          });
        }
        if (Array.isArray(subData)) {
          setSubscriptions(subData);
        }
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [isOpen, candidateId]);

  const handleSavePrefs = async () => {
    setSaving(true);
    setError(null);
    setMessage(null);
    try {
      const res = await fetch('/api/job-alerts/preferences', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          candidate_id: candidateId,
          ...prefs,
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || 'Erreur de sauvegarde');
      setMessage(fr ? 'Préférences d’alertes enregistrées !' : 'Alert preferences saved!');
    } catch (e: any) {
      setError(e.message);
    } finally {
      setSaving(false);
    }
  };

  const handleRunAlerts = async () => {
    setRunningAlerts(true);
    setError(null);
    setMessage(null);
    try {
      const res = await fetch('/api/job-alerts/run', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ candidate_id: candidateId }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || 'Erreur d’exécution');
      const count = data.delivered || (data.alerts ? data.alerts.length : 0);
      setMessage(
        fr
          ? `${count} nouvelle(s) opportunité(s) détectée(s) et notifiée(s) !`
          : `${count} matching opportunity(ies) identified and notified!`
      );
    } catch (e: any) {
      setError(e.message);
    } finally {
      setRunningAlerts(false);
    }
  };

  const handleLinkAccount = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!externalId.trim()) return;
    setLinking(true);
    setError(null);
    try {
      const res = await fetch('/api/messaging/link', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          candidate_id: candidateId,
          provider,
          external_id: externalId.trim(),
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || 'Erreur de liaison');
      setExternalId('');
      // Reload subscriptions
      const subRes = await fetch(`/api/messaging/subscriptions?candidate_id=${encodeURIComponent(candidateId)}`);
      const subData = await subRes.json();
      if (Array.isArray(subData)) setSubscriptions(subData);
      setMessage(
        fr
          ? `Compte ${provider === 'whatsapp' ? 'WhatsApp' : 'Telegram'} lié avec succès !`
          : `${provider === 'whatsapp' ? 'WhatsApp' : 'Telegram'} account successfully linked!`
      );
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLinking(false);
    }
  };

  const handleUnlink = async (sub: MessagingSubscription) => {
    try {
      await fetch('/api/messaging/unlink', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          candidate_id: candidateId,
          provider: sub.provider,
          external_id: sub.external_id,
        }),
      });
      setSubscriptions((prev) => prev.filter((s) => !(s.provider === sub.provider && s.external_id === sub.external_id)));
    } catch (e) {
      console.error(e);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-sm animate-fadeIn">
      <div className="relative w-full max-w-3xl max-h-[90vh] flex flex-col bg-[#0b1220] border border-slate-700/80 rounded-2xl shadow-2xl overflow-hidden">
        {/* Header */}
        <div className="flex items-center justify-between p-6 border-b border-slate-800 bg-[#0d1527]">
          <div className="flex items-center space-x-3">
            <div className="p-2.5 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-emerald-400">
              <Bell className="w-6 h-6" />
            </div>
            <div>
              <h2 className="text-xl font-bold text-white">
                {fr ? 'Alertes Emploi & Connecteur Messagerie' : 'Job Alerts & Messaging Bot'}
              </h2>
              <p className="text-xs text-slate-400 mt-0.5">
                {fr ? 'Recevez les nouvelles offres directement sur WhatsApp / Telegram' : 'Get new opportunities delivered to WhatsApp / Telegram'}
              </p>
            </div>
          </div>
          <button onClick={onClose} className="p-2 rounded-xl text-slate-400 hover:text-white hover:bg-slate-800 transition-colors">
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Content */}
        <div className="flex-1 overflow-y-auto p-6 space-y-6">
          {loading && (
            <div className="py-12 flex justify-center text-slate-400">
              <Loader2 className="w-6 h-6 animate-spin text-emerald-400" />
            </div>
          )}

          {message && (
            <div className="p-4 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-emerald-300 text-sm flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 shrink-0" />
              <span>{message}</span>
            </div>
          )}

          {error && (
            <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-300 text-sm flex items-center gap-2">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {/* Preferences Form */}
          <div className="p-5 rounded-2xl bg-[#0d1424] border border-slate-800 space-y-4">
            <h3 className="text-sm font-bold uppercase tracking-wider text-white flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-emerald-400" />
              <span>{fr ? 'Critères des Alertes Automatisées' : 'Automated Alert Criteria'}</span>
            </h3>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-semibold text-slate-400 mb-1.5">
                  {fr ? 'Seuil Minimum de Match (%)' : 'Minimum Match Score (%)'}
                </label>
                <input
                  type="number"
                  min="0"
                  max="100"
                  value={prefs.min_match_score}
                  onChange={(e) => setPrefs({ ...prefs, min_match_score: Number(e.target.value) })}
                  className="w-full p-2.5 rounded-xl bg-slate-900 border border-slate-700/80 text-sm text-white focus:outline-none focus:border-emerald-500"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-400 mb-1.5">
                  {fr ? 'Fréquence de Réception' : 'Delivery Frequency'}
                </label>
                <select
                  value={prefs.frequency}
                  onChange={(e) => setPrefs({ ...prefs, frequency: e.target.value })}
                  className="w-full p-2.5 rounded-xl bg-slate-900 border border-slate-700/80 text-sm text-white focus:outline-none focus:border-emerald-500"
                >
                  <option value="daily">{fr ? 'Quotidienne' : 'Daily'}</option>
                  <option value="weekly">{fr ? 'Hebdomadaire' : 'Weekly'}</option>
                </select>
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-6 pt-2">
              <label className="flex items-center space-x-2 cursor-pointer text-xs text-slate-300">
                <input
                  type="checkbox"
                  checked={prefs.remote_only}
                  onChange={(e) => setPrefs({ ...prefs, remote_only: e.target.checked })}
                  className="w-4 h-4 rounded text-emerald-500 focus:ring-emerald-500 bg-slate-900 border-slate-700"
                />
                <span>{fr ? 'Offres en télétravail (Remote) uniquement' : 'Remote jobs only'}</span>
              </label>

              <label className="flex items-center space-x-2 cursor-pointer text-xs text-slate-300">
                <input
                  type="checkbox"
                  checked={prefs.enabled}
                  onChange={(e) => setPrefs({ ...prefs, enabled: e.target.checked })}
                  className="w-4 h-4 rounded text-emerald-500 focus:ring-emerald-500 bg-slate-900 border-slate-700"
                />
                <span>{fr ? 'Alertes actives' : 'Alerts enabled'}</span>
              </label>
            </div>

            <div className="flex flex-wrap items-center justify-between gap-3 pt-3 border-t border-slate-800">
              <button
                onClick={handleSavePrefs}
                disabled={saving}
                className="px-4 py-2 bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold rounded-xl text-xs transition-colors disabled:opacity-50"
              >
                {saving ? (fr ? 'Enregistrement…' : 'Saving…') : (fr ? 'Sauvegarder les critères' : 'Save Criteria')}
              </button>

              <button
                onClick={handleRunAlerts}
                disabled={runningAlerts}
                className="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 font-semibold rounded-xl text-xs flex items-center gap-1.5 transition-colors disabled:opacity-50"
              >
                {runningAlerts ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Send className="w-3.5 h-3.5 text-cyan-400" />}
                <span>{fr ? 'Lancer une vérification immédiate' : 'Run Check Now'}</span>
              </button>
            </div>
          </div>

          {/* Messaging Bot Connection */}
          <div className="p-5 rounded-2xl bg-[#0d1424] border border-slate-800 space-y-4">
            <h3 className="text-sm font-bold uppercase tracking-wider text-white flex items-center gap-2">
              <MessageSquare className="w-4 h-4 text-cyan-400" />
              <span>{fr ? 'Liaison WhatsApp & Telegram' : 'Link WhatsApp / Telegram Bot'}</span>
            </h3>

            <form onSubmit={handleLinkAccount} className="space-y-3">
              <div className="flex flex-col sm:flex-row gap-3">
                <select
                  value={provider}
                  onChange={(e: any) => setProvider(e.target.value)}
                  className="p-2.5 rounded-xl bg-slate-900 border border-slate-700/80 text-sm text-white focus:outline-none focus:border-cyan-500 sm:w-44"
                >
                  <option value="whatsapp">WhatsApp</option>
                  <option value="telegram">Telegram</option>
                </select>

                <div className="flex-1 relative">
                  <input
                    type="text"
                    value={externalId}
                    onChange={(e) => setExternalId(e.target.value)}
                    placeholder={
                      provider === 'whatsapp'
                        ? '+226XXXXXXXX ou +221XXXXXXXX'
                        : '@username ou Chat ID Telegram'
                    }
                    className="w-full p-2.5 rounded-xl bg-slate-900 border border-slate-700/80 text-sm text-white focus:outline-none focus:border-cyan-500"
                  />
                </div>

                <button
                  type="submit"
                  disabled={linking || !externalId.trim()}
                  className="px-5 py-2.5 bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-bold rounded-xl text-xs transition-colors disabled:opacity-50 shrink-0"
                >
                  {linking ? (fr ? 'Liaison…' : 'Linking…') : (fr ? 'Lier le canal' : 'Link Channel')}
                </button>
              </div>
            </form>

            {/* Active Subscriptions List */}
            <div className="space-y-2 pt-2">
              <label className="text-xs font-semibold text-slate-400">
                {fr ? 'Canaux actuellement liés :' : 'Currently linked channels:'}
              </label>

              {subscriptions.length === 0 ? (
                <p className="text-xs text-slate-500 italic">
                  {fr ? 'Aucun numéro ou compte relié pour le moment.' : 'No channels linked yet.'}
                </p>
              ) : (
                <div className="space-y-2">
                  {subscriptions.map((sub) => (
                    <div
                      key={`${sub.provider}-${sub.external_id}`}
                      className="p-3 rounded-xl bg-slate-900 border border-slate-800 flex items-center justify-between text-xs"
                    >
                      <div className="flex items-center space-x-3">
                        <span className="font-bold text-white uppercase font-mono px-2 py-0.5 rounded bg-slate-800 border border-slate-700">
                          {sub.provider}
                        </span>
                        <span className="text-slate-300 font-mono">{sub.external_id}</span>
                      </div>
                      <button
                        onClick={() => handleUnlink(sub)}
                        className="text-xs text-rose-400 hover:text-rose-300"
                      >
                        {fr ? 'Délier' : 'Unlink'}
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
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
