export type Language = 'fr' | 'en' | 'pt' | 'ar';

export interface Translations {
  nav: {
    jobs: string;
    matching: string;
    applications: string;
    interview: string;
    profile: string;
    recruiter: string;
    copilot: string;
    tagline: string;
  };
  jobs: {
    search_placeholder: string;
    country_all: string;
    remote_only: string;
    post_job: string;
    match_score: string;
    letter_pitch: string;
    apply: string;
    remote_badge: string;
    view_details: string;
    closing_soon: string;
    no_jobs_found: string;
  };
  matching: {
    title: string;
    subtitle: string;
    select_job: string;
    matched_skills: string;
    missing_skills: string;
    strategic_advice: string;
    generate_pack: string;
    mobility: string;
    remote_compatible: string;
  };
  applications: {
    title: string;
    total: string;
    sent: string;
    interviews: string;
    offers: string;
    status_saved: string;
    status_applied: string;
    status_interview: string;
    status_offer: string;
    status_rejected: string;
    no_applications: string;
  };
  interview: {
    title: string;
    subtitle: string;
    target_role: string;
    category: string;
    generate_btn: string;
    star_method: string;
    checklist_title: string;
    before_phase: string;
    during_phase: string;
    after_phase: string;
  };
  profile: {
    available: string;
    busy: string;
    explore_jobs: string;
    scan_cv: string;
    skills_title: string;
    pitch_title: string;
    education_title: string;
    experience_years: string;
    mcp_id: string;
  };
  copilot: {
    title: string;
    subtitle: string;
    placeholder: string;
    quick_remote: string;
    quick_matching: string;
    quick_interview: string;
  };
  common: {
    close: string;
    copy: string;
    copied: string;
    save: string;
    loading: string;
  };
}

export const translations: Record<Language, Translations> = {
  fr: {
    nav: {
      jobs: 'Offres Tech',
      matching: 'Matching IA',
      applications: 'Candidatures',
      interview: 'Studio Entretien',
      profile: 'Mon Profil',
      recruiter: 'Recruteur',
      copilot: 'Copilot IA',
      tagline: 'Accélérateur de carrière tech panafricain & Serveur MCP',
    },
    jobs: {
      search_placeholder: 'Rechercher un poste, une techno, une entreprise (Wave, Paystack, Flutterwave)...',
      country_all: 'Tous les pays africains',
      remote_only: '100% Télétravail (Remote)',
      post_job: 'Publier une offre',
      match_score: 'Score Match IA',
      letter_pitch: 'Lettre & Pitch',
      apply: 'Postuler',
      remote_badge: 'Télétravail',
      view_details: 'Voir le détail',
      closing_soon: 'Clôture prochaine',
      no_jobs_found: 'Aucune offre trouvée correspondant à ces filtres.',
    },
    matching: {
      title: 'Calculateur d’Adéquation & Gap Analysis',
      subtitle: 'Algorithme pondéré analysant les prérequis, compétences acquises et mobilité',
      select_job: 'Sélectionnez une opportunité tech',
      matched_skills: 'Compétences Validées',
      missing_skills: 'Compétences à Développer (Lacunes)',
      strategic_advice: 'Recommandation Stratégique IA',
      generate_pack: 'Générer Lettre & Pitch pour cette offre',
      mobility: 'Mobilité Géographique',
      remote_compatible: 'Compatible Télétravail',
    },
    applications: {
      title: 'Pipeline de Candidatures & Suivi',
      total: 'Total Suivies',
      sent: 'Candidatures Envoyées',
      interviews: 'Entretiens Décrochés',
      offers: 'Offres Reçues 🎉',
      status_saved: 'Sauvegardée',
      status_applied: 'Postulée',
      status_interview: 'Entretien',
      status_offer: 'Offre reçue',
      status_rejected: 'Refusée',
      no_applications: 'Aucune candidature suivie pour le moment. Cliquez sur "Postuler" depuis les offres !',
    },
    interview: {
      title: 'Studio d’Entretien & Coaching STAR',
      subtitle: 'Simulateur de questions d’entretien techniques et comportementales adaptées aux entreprises tech',
      target_role: 'Poste & Stack ciblés',
      category: 'Type de questions',
      generate_btn: 'Générer les Questions avec l’IA',
      star_method: 'Méthodologie STAR (Situation, Tâche, Action, Résultat)',
      checklist_title: 'Checklist de Préparation Interactive',
      before_phase: 'Phase 1 : Avant l’entretien',
      during_phase: 'Phase 2 : Pendant l’entretien',
      after_phase: 'Phase 3 : Suivi après l’entretien',
    },
    profile: {
      available: '● Immédiatement Disponible',
      busy: 'En poste',
      explore_jobs: 'Voir les offres adaptées',
      scan_cv: 'Analyser mon CV (IA)',
      skills_title: 'Compétences Techniques & Outils Maîtrisés',
      pitch_title: 'Pitch Professionnel',
      education_title: 'Formation & Portfolio',
      experience_years: "an(s) d'expérience",
      mcp_id: 'Identifiant MCP Unique',
    },
    copilot: {
      title: 'JobPilot Copilot IA',
      subtitle: 'Assistant conversationnel spécialisé dans la tech africaine',
      placeholder: 'Posez une question sur les offres, salaires ou entretiens...',
      quick_remote: 'Trouve-moi des opportunités en télétravail',
      quick_matching: 'Quel est mon meilleur score de compatibilité ?',
      quick_interview: 'Prépare-moi pour un entretien technique Python',
    },
    common: {
      close: 'Fermer',
      copy: 'Copier',
      copied: 'Copié !',
      save: 'Enregistrer',
      loading: 'Chargement en cours...',
    },
  },
  en: {
    nav: {
      jobs: 'Tech Jobs',
      matching: 'AI Matching',
      applications: 'Applications',
      interview: 'Interview Studio',
      profile: 'My Profile',
      recruiter: 'Recruiter',
      copilot: 'AI Copilot',
      tagline: 'Pan-African Tech Career Accelerator & MCP Server',
    },
    jobs: {
      search_placeholder: 'Search by role, tech stack, company (Wave, Paystack, Flutterwave)...',
      country_all: 'All African Countries',
      remote_only: '100% Remote Only',
      post_job: 'Post a Job',
      match_score: 'AI Match Score',
      letter_pitch: 'Cover Letter & Pitch',
      apply: 'Apply Now',
      remote_badge: 'Remote Allowed',
      view_details: 'View Details',
      closing_soon: 'Closing Soon',
      no_jobs_found: 'No tech jobs found matching your criteria.',
    },
    matching: {
      title: 'AI Compatibility & Gap Analysis',
      subtitle: 'Weighted matching algorithm analyzing required skills, strengths, and mobility',
      select_job: 'Select a tech opportunity',
      matched_skills: 'Validated Skills',
      missing_skills: 'Skills to Develop (Gaps)',
      strategic_advice: 'AI Strategic Recommendation',
      generate_pack: 'Generate Cover Letter & Pitch',
      mobility: 'Geographic Mobility',
      remote_compatible: 'Remote Compatible',
    },
    applications: {
      title: 'Application Pipeline & Tracking',
      total: 'Total Tracked',
      sent: 'Applications Sent',
      interviews: 'Interviews Scheduled',
      offers: 'Job Offers 🎉',
      status_saved: 'Saved',
      status_applied: 'Applied',
      status_interview: 'Interviewing',
      status_offer: 'Offer Received',
      status_rejected: 'Declined',
      no_applications: 'No applications tracked yet. Click "Apply" on any job card!',
    },
    interview: {
      title: 'Interview Studio & STAR Coaching',
      subtitle: 'Simulate technical and cultural interview questions tailored to African tech companies',
      target_role: 'Target Role & Stack',
      category: 'Question Category',
      generate_btn: 'Generate Questions with AI',
      star_method: 'STAR Framework (Situation, Task, Action, Result)',
      checklist_title: 'Interactive Preparation Checklist',
      before_phase: 'Phase 1: Pre-Interview Prep',
      during_phase: 'Phase 2: During the Interview',
      after_phase: 'Phase 3: Post-Interview Follow-Up',
    },
    profile: {
      available: '● Immediately Available',
      busy: 'Employed',
      explore_jobs: 'Explore Matching Jobs',
      scan_cv: 'Scan My CV (AI)',
      skills_title: 'Technical Skills & Mastered Tools',
      pitch_title: 'Professional Pitch',
      education_title: 'Education & Portfolio',
      experience_years: 'year(s) of experience',
      mcp_id: 'Unique MCP Identifier',
    },
    copilot: {
      title: 'JobPilot AI Copilot',
      subtitle: 'Conversational assistant specialized in African tech careers',
      placeholder: 'Ask a question about jobs, salary benchmarks, or interviews...',
      quick_remote: 'Find remote tech internships',
      quick_matching: 'What is my highest match score?',
      quick_interview: 'Prep me for a Python backend interview',
    },
    common: {
      close: 'Close',
      copy: 'Copy',
      copied: 'Copied!',
      save: 'Save',
      loading: 'Loading...',
    },
  },
  pt: {
    nav: {
      jobs: 'Vagas Tech',
      matching: 'Matching IA',
      applications: 'Candidaturas',
      interview: 'Estúdio Entrevista',
      profile: 'Meu Perfil',
      recruiter: 'Recrutador',
      copilot: 'Copilot IA',
      tagline: 'Acelerador de carreira tech pan-africano & Servidor MCP',
    },
    jobs: {
      search_placeholder: 'Pesquisar vaga, stack, empresa (Wave, Paystack, Flutterwave)...',
      country_all: 'Todos os países africanos',
      remote_only: '100% Remoto',
      post_job: 'Publicar Vaga',
      match_score: 'Score Match IA',
      letter_pitch: 'Carta & Pitch',
      apply: 'Candidatar-se',
      remote_badge: 'Remoto',
      view_details: 'Ver detalhes',
      closing_soon: 'Encerra em breve',
      no_jobs_found: 'Nenhuma vaga encontrada com esses filtros.',
    },
    matching: {
      title: 'Compatibilidade IA & Análise de Lacunas',
      subtitle: 'Algoritmo ponderado analisando requisitos, competências e mobilidade',
      select_job: 'Selecione uma oportunidade tech',
      matched_skills: 'Competências Validadas',
      missing_skills: 'Competências a Desenvolver',
      strategic_advice: 'Recomendação Estratégica IA',
      generate_pack: 'Gerar Carta & Pitch para esta vaga',
      mobility: 'Mobilidade Geográfica',
      remote_compatible: 'Compatível com Remoto',
    },
    applications: {
      title: 'Pipeline de Candidaturas',
      total: 'Total',
      sent: 'Enviadas',
      interviews: 'Entrevistas',
      offers: 'Ofertas 🎉',
      status_saved: 'Salva',
      status_applied: 'Candidatado',
      status_interview: 'Entrevista',
      status_offer: 'Oferta recebida',
      status_rejected: 'Recusada',
      no_applications: 'Nenhuma candidatura registada.',
    },
    interview: {
      title: 'Estúdio de Entrevista & Coaching STAR',
      subtitle: 'Simule perguntas técnicas e comportamentais adaptadas a empresas tech',
      target_role: 'Cargo e Stack alvo',
      category: 'Categoria',
      generate_btn: 'Gerar Perguntas com IA',
      star_method: 'Metodologia STAR (Situação, Tarefa, Ação, Resultado)',
      checklist_title: 'Checklist de Preparação Interativa',
      before_phase: 'Fase 1: Antes da entrevista',
      during_phase: 'Fase 2: Durante a entrevista',
      after_phase: 'Fase 3: Pós-entrevista',
    },
    profile: {
      available: '● Disponível Imediatamente',
      busy: 'Empregado',
      explore_jobs: 'Ver vagas compatíveis',
      scan_cv: 'Analisar meu CV (IA)',
      skills_title: 'Competências Técnicas & Ferramentas',
      pitch_title: 'Resumo Profissional',
      education_title: 'Formação & Portfólio',
      experience_years: 'ano(s) de experiência',
      mcp_id: 'Identificador MCP Único',
    },
    copilot: {
      title: 'JobPilot Copilot IA',
      subtitle: 'Assistente especializado no ecossistema tech africano',
      placeholder: 'Faça uma pergunta sobre vagas, salários ou entrevistas...',
      quick_remote: 'Encontrar oportunidades remotas',
      quick_matching: 'Qual é a minha melhor pontuação?',
      quick_interview: 'Preparar entrevista técnica Python',
    },
    common: {
      close: 'Fechar',
      copy: 'Copiar',
      copied: 'Copiado!',
      save: 'Salvar',
      loading: 'Carregando...',
    },
  },
  ar: {
    nav: {
      jobs: 'الوظائف التقنية',
      matching: 'المطابقة الذكية',
      applications: 'الترشيحات',
      interview: 'استوديو المقابلات',
      profile: 'ملفي الشخصي',
      recruiter: 'مساحة التوظيف',
      copilot: 'المساعد الذكي',
      tagline: 'مسرّع المسار التقني الإفريقي وخادم MCP',
    },
    jobs: {
      search_placeholder: 'ابحث عن وظيفة، مهارة تقنية أو شركة...',
      country_all: 'جميع الدول الإفريقية',
      remote_only: 'عمل عن بعد 100%',
      post_job: 'نشر وظيفة',
      match_score: 'نسبة التوافق',
      letter_pitch: 'رسالة التقديم',
      apply: 'تقديم الآن',
      remote_badge: 'عن بعد',
      view_details: 'عرض التفاصيل',
      closing_soon: 'يغلق قريباً',
      no_jobs_found: 'لم يتم العثور على وظائف مطابقة.',
    },
    matching: {
      title: 'تحليل التوافق والفجوات بالذكاء الاصطناعي',
      subtitle: 'خوارزمية ذكية لتحليل المهارات المطلوبة والفرص المتاحة',
      select_job: 'اختر فرصة تقنية',
      matched_skills: 'المهارات المتوفرة',
      missing_skills: 'مهارات للتطوير',
      strategic_advice: 'التوصية الاستراتيجية',
      generate_pack: 'إنشاء ملف التقديم لهذه الوظيفة',
      mobility: 'الحركية الجغرافية',
      remote_compatible: 'متاح عن بعد',
    },
    applications: {
      title: 'متابعة طلبات التوظيف',
      total: 'الإجمالي',
      sent: 'المرسلة',
      interviews: 'المقابلات',
      offers: 'العروض 🎉',
      status_saved: 'محفوظة',
      status_applied: 'تم التقديم',
      status_interview: 'مقابلة',
      status_offer: 'عرض عمل',
      status_rejected: 'مرفوضة',
      no_applications: 'لا توجد طلبات مسجلة حالياً.',
    },
    interview: {
      title: 'استوديو المقابلات ومنهجية STAR',
      subtitle: 'تدرب على أسئلة تقنية وسلوكية مخصصة لشركات التكنولوجيا',
      target_role: 'الوظيفة المستهدفة',
      category: 'نوع الأسئلة',
      generate_btn: 'توليد الأسئلة بالذكاء الاصطناعي',
      star_method: 'منهجية STAR (الموقف، المهمة، الإجراء، النتيجة)',
      checklist_title: 'قائمة التحضير التفاعلية',
      before_phase: 'المرحلة 1: قبل المقابلة',
      during_phase: 'المرحلة 2: أثناء المقابلة',
      after_phase: 'المرحلة 3: المتابعة بعد المقابلة',
    },
    profile: {
      available: '● متاح فوراً',
      busy: 'على رأس عمل',
      explore_jobs: 'استكشاف الوظائف المناسبة',
      scan_cv: 'تحليل السيرة الذاتية',
      skills_title: 'المهارات والأدوات التقنية',
      pitch_title: 'الملخص المهني',
      education_title: 'التعليم ومعرض الأعمال',
      experience_years: 'سنوات خبرة',
      mcp_id: 'معرف MCP الفريد',
    },
    copilot: {
      title: 'مساعد JobPilot الذكي',
      subtitle: 'مساعد متخصص في المهن التقنية بإفريقيا',
      placeholder: 'اطرح سؤالاً حول الوظائف أو المقابلات...',
      quick_remote: 'ابحث عن فرص عمل عن بعد',
      quick_matching: 'ما هو أعلى توافق لي؟',
      quick_interview: 'جهزني لمقابلة Python',
    },
    common: {
      close: 'إغلاق',
      copy: 'نسخ',
      copied: 'تم النسخ!',
      save: 'حفظ',
      loading: 'جاري التحميل...',
    },
  },
};
