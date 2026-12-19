import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Languages, ArrowRight, CheckCircle2, AlertCircle, Volume2 } from 'lucide-react';
import SidebarLayout from '../components/SidebarLayout';
import { useInterviewFlow } from '../context/InterviewContext';

const LANGUAGES = [
  {
    name: 'English',
    native: 'English',
    locale: 'en-IN',
    desc: 'Questions, neural voice output, speech recognition, and evaluation in English.',
  },
  {
    name: 'Tamil',
    native: 'தமிழ்',
    locale: 'ta-IN',
    desc: 'தமிழ் மொழியில் கேள்விகள், AI குரல் (TTS), பேச்சு அங்கீகாரம் (STT) மற்றும் மதிப்பீடு.',
  },
  {
    name: 'Hindi',
    native: 'हिन्दी',
    locale: 'hi-IN',
    desc: 'हिन्दी में प्रश्न, AI आवाज़ (TTS), स्पीच रिकग्निशन (STT) और मूल्यांकन।',
  },
];

export default function LanguagePage() {
  const navigate = useNavigate();
  const { flow, updateFlow } = useInterviewFlow();
  const [selectedLang, setSelectedLang] = useState(flow.language || '');
  const [error, setError] = useState('');

  if (!flow.resumeId || !flow.jobRole) {
    return (
      <SidebarLayout title="Language Preference" subtitle="Step 3 of Interview Setup">
        <div className="bg-amber-50 border border-amber-200 rounded-2xl p-6 max-w-xl">
          <div className="flex items-start gap-3">
            <AlertCircle className="w-5 h-5 text-amber-600 shrink-0 mt-0.5" />
            <div>
              <h3 className="font-bold text-amber-950">Complete Previous Steps</h3>
              <p className="text-sm text-amber-800 mt-1">
                Please select a resume and target job role before selecting your interview language.
              </p>
              <button
                type="button"
                onClick={() => navigate(!flow.resumeId ? '/resume-upload' : '/job-role')}
                className="mt-4 px-4 py-2 rounded-xl bg-brand-600 text-white text-sm font-semibold hover:bg-brand-700"
              >
                Go Back
              </button>
            </div>
          </div>
        </div>
      </SidebarLayout>
    );
  }

  const handleContinue = () => {
    if (!selectedLang) {
      setError('Please select an interview language.');
      return;
    }
    updateFlow({ language: selectedLang });
    navigate('/configure-interview');
  };

  return (
    <SidebarLayout
      title="Select Interview Language"
      subtitle={`Step 3 of Interview Setup · Role: ${flow.jobRole}`}
    >
      <div className="space-y-6 max-w-4xl">
        {error && (
          <div className="p-3.5 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-sm flex items-center gap-2">
            <AlertCircle className="w-4 h-4" />
            <span>{error}</span>
          </div>
        )}

        <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
          {LANGUAGES.map((lang) => {
            const active = selectedLang === lang.name;
            return (
              <button
                key={lang.name}
                type="button"
                onClick={() => {
                  setSelectedLang(lang.name);
                  setError('');
                }}
                className={`text-left p-6 rounded-2xl border-2 transition-all flex flex-col justify-between ${
                  active
                    ? 'border-brand-600 bg-brand-50 shadow-md'
                    : 'border-slate-200 bg-white hover:border-slate-300'
                }`}
              >
                <div>
                  <div className="flex items-center justify-between mb-4">
                    <div
                      className={`w-11 h-11 rounded-xl flex items-center justify-center ${
                        active ? 'bg-brand-600 text-white' : 'bg-slate-100 text-slate-600'
                      }`}
                    >
                      <Languages className="w-6 h-6" />
                    </div>
                    {active && <CheckCircle2 className="w-6 h-6 text-brand-600" />}
                  </div>
                  <h3 className="text-lg font-bold text-slate-900">{lang.name}</h3>
                  <p className="text-base font-semibold text-brand-700 mt-0.5">{lang.native}</p>
                  <p className="text-xs text-slate-600 mt-3 leading-relaxed">{lang.desc}</p>
                </div>

                <div className="mt-4 pt-3 border-t border-slate-200/70 flex items-center gap-1.5 text-xs font-medium text-slate-500">
                  <Volume2 className="w-3.5 h-3.5" />
                  <span>Voice & STT Locale: {lang.locale}</span>
                </div>
              </button>
            );
          })}
        </div>

        <div className="flex justify-end">
          <button
            type="button"
            onClick={handleContinue}
            className="inline-flex items-center gap-2 px-6 py-3 rounded-xl bg-brand-600 hover:bg-brand-700 text-white font-semibold text-sm shadow-sm"
          >
            <span>Next: Configure Interview</span>
            <ArrowRight className="w-4 h-4" />
          </button>
        </div>
      </div>
    </SidebarLayout>
  );
}
