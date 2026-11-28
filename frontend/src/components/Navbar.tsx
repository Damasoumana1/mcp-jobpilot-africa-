import React from 'react';
import { Briefcase, Target, FileText, Mic, User, Bot, Sparkles, Bell } from 'lucide-react';
import { useLanguage } from '../i18n/LanguageContext';

interface NavbarProps {
  activeTab: string;
  setActiveTab: (tab: string) => void;
  openCopilot: () => void;
  applicationsCount: number;
  jobsCount: number;
  userName?: string;
  onOpenAuth: () => void;
  onOpenAccount: () => void;
  onOpenAlerts?: () => void;
  onLogout: () => void;
}

export const Navbar: React.FC<NavbarProps> = ({
  activeTab,
  setActiveTab,
  openCopilot,
  applicationsCount,
  jobsCount,
  userName,
  onOpenAuth,
  onOpenAccount,
  onOpenAlerts,
  onLogout,
}) => {
  const { lang, setLang, t } = useLanguage();

  const navItems = [
    { id: 'jobs', label: t.nav.jobs, icon: Briefcase, badge: jobsCount },
    { id: 'matching', label: t.nav.matching, icon: Target },
    { id: 'applications', label: t.nav.applications, icon: FileText, badge: applicationsCount },
    { id: 'interview', label: t.nav.interview, icon: Mic },
    { id: 'profile', label: t.nav.profile, icon: User },
  ];

  return (
    <header className="sticky top-0 z-40 backdrop-blur-xl bg-[#090d16]/85 border-b border-slate-800/80">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-20">
          
          {/* Logo & Branding */}
          <div className="flex items-center space-x-3 cursor-pointer" onClick={() => setActiveTab('jobs')}>
            <div className="relative flex items-center justify-center w-11 h-11 rounded-xl bg-gradient-to-tr from-emerald-500 to-cyan-500 p-0.5 shadow-lg shadow-emerald-500/20">
              <div className="w-full h-full bg-[#0a0f1d] rounded-[10px] flex items-center justify-center">
                <Sparkles className="w-6 h-6 text-emerald-400 animate-pulse" />
              </div>
            </div>
            <div>
              <div className="flex items-center space-x-2">
                <span className="font-display font-extrabold text-xl tracking-tight bg-gradient-to-r from-emerald-400 via-teal-300 to-cyan-400 bg-clip-text text-transparent">
                  JobPilot Africa
                </span>
                <span className="px-2 py-0.5 text-[10px] font-semibold tracking-wider uppercase rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/30">
                  MCP FastMCP
                </span>
              </div>
              <p className="text-xs text-slate-400 hidden sm:block">
                {t.nav.tagline}
              </p>
            </div>
          </div>

          {/* Navigation Links */}
          <nav className="hidden md:flex items-center space-x-1">
            {navItems.map((item) => {
              const Icon = item.icon;
              const isActive = activeTab === item.id;
              return (
                <button
                  key={item.id}
                  onClick={() => setActiveTab(item.id)}
                  className={`relative flex items-center space-x-2 px-3.5 py-2 rounded-lg text-sm font-medium transition-all duration-200 ${
                    isActive
                      ? 'text-white bg-slate-800/90 shadow-sm border border-slate-700/80'
                      : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/40'
                  }`}
                >
                  <Icon className={`w-4 h-4 ${isActive ? 'text-emerald-400' : 'text-slate-400'}`} />
                  <span>{item.label}</span>
                  {item.badge !== undefined && item.badge > 0 && (
                    <span className={`ml-1 px-1.5 py-0.2 rounded-full text-[10px] font-bold ${
                      isActive ? 'bg-emerald-500/20 text-emerald-300' : 'bg-slate-800 text-slate-400'
                    }`}>
                      {item.badge}
                    </span>
                  )}
                  {isActive && (
                    <span className="absolute bottom-0 left-2 right-2 h-[2px] bg-gradient-to-r from-emerald-400 to-cyan-400 rounded-full" />
                  )}
                </button>
              );
            })}
          </nav>

          {/* Actions: Language Switcher & Copilot Button */}
          <div className="flex items-center space-x-3">
            {userName ? (
              <>
                <span className="hidden lg:block max-w-36 truncate text-xs text-slate-300">{userName}</span>
                <button
                  type="button"
                  onClick={onOpenAccount}
                  className="px-3 py-2 rounded-xl border border-slate-700 text-xs text-slate-300 hover:text-white"
                >
                  {lang === 'fr' ? 'Mon compte' : 'Account'}
                </button>
                <button
                  type="button"
                  onClick={onLogout}
                  className="px-3 py-2 rounded-xl border border-slate-700 text-xs text-slate-300 hover:text-white"
                >
                  {lang === 'fr' ? 'Quitter' : 'Sign out'}
                </button>
              </>
            ) : (
              <button
                type="button"
                onClick={onOpenAuth}
                className="px-3.5 py-2 rounded-xl border border-emerald-500/40 text-sm font-semibold text-emerald-300 hover:bg-emerald-500/10"
              >
                {lang === 'fr' ? 'Connexion' : 'Sign in'}
              </button>
            )}
            
            {/* Language Selector */}
            <div className="flex items-center bg-slate-900 border border-slate-700/80 rounded-xl p-1 shadow-inner">
              <button
                onClick={() => setLang('fr')}
                className={`px-2.5 py-1 rounded-lg text-xs font-bold transition-all ${
                  lang === 'fr'
                    ? 'bg-emerald-500 text-slate-950 shadow-md'
                    : 'text-slate-400 hover:text-slate-200'
                }`}
                title="Français"
              >
                FR
              </button>
              <button
                onClick={() => setLang('en')}
                className={`px-2.5 py-1 rounded-lg text-xs font-bold transition-all ${
                  lang === 'en'
                    ? 'bg-emerald-500 text-slate-950 shadow-md'
                    : 'text-slate-400 hover:text-slate-200'
                }`}
                title="English"
              >
                EN
              </button>
            </div>

            {onOpenAlerts && (
              <button
                onClick={onOpenAlerts}
                className="p-2.5 rounded-xl border border-slate-700/80 bg-slate-900 text-slate-300 hover:text-emerald-400 hover:border-emerald-500/50 transition-colors"
                title={lang === 'fr' ? 'Alertes Emploi & Bot' : 'Job Alerts & Bot'}
              >
                <Bell className="w-4 h-4" />
              </button>
            )}

            <button
              onClick={openCopilot}
              className="flex items-center space-x-2 px-3.5 py-2 rounded-xl text-sm font-semibold bg-gradient-to-r from-emerald-500 to-teal-500 hover:from-emerald-400 hover:to-teal-400 text-slate-950 shadow-lg shadow-emerald-500/25 transition-all duration-200 transform hover:-translate-y-0.5 active:translate-y-0"
            >
              <Bot className="w-4 h-4" />
              <span className="hidden sm:inline">{t.nav.copilot}</span>
            </button>
          </div>

        </div>
      </div>
      
      {/* Mobile Navigation bar */}
      <div className="md:hidden flex overflow-x-auto py-2 px-4 space-x-2 border-t border-slate-800/60 bg-[#090d16]/95">
        {navItems.map((item) => {
          const Icon = item.icon;
          const isActive = activeTab === item.id;
          return (
            <button
              key={item.id}
              onClick={() => setActiveTab(item.id)}
              className={`flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-xs font-medium whitespace-nowrap shrink-0 ${
                isActive ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/40' : 'text-slate-400 hover:text-white'
              }`}
            >
              <Icon className="w-3.5 h-3.5" />
              <span>{item.label}</span>
            </button>
          );
        })}
      </div>
    </header>
  );
};

