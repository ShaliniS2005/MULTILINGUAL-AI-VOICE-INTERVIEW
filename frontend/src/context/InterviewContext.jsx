import { createContext, useContext, useEffect, useState } from 'react';

const STORAGE_KEY = 'voxhire_interview_flow';

const DEFAULT_FLOW = {
  resumeId: '',
  resumeName: '',
  jobRole: '',
  customJobDescription: '',
  language: '',
  interviewType: 'Mixed',
  difficulty: 'Intermediate',
  questionCount: 5,
  durationMinutes: 15,
  interviewId: '',
};

const InterviewFlowContext = createContext(null);

export function InterviewFlowProvider({ children }) {
  const [flow, setFlow] = useState(() => {
    try {
      const saved = sessionStorage.getItem(STORAGE_KEY);
      return saved ? { ...DEFAULT_FLOW, ...JSON.parse(saved) } : DEFAULT_FLOW;
    } catch {
      return DEFAULT_FLOW;
    }
  });

  useEffect(() => {
    sessionStorage.setItem(STORAGE_KEY, JSON.stringify(flow));
  }, [flow]);

  const updateFlow = (patch) => {
    setFlow((prev) => ({ ...prev, ...patch }));
  };

  const resetFlow = () => {
    sessionStorage.removeItem(STORAGE_KEY);
    setFlow(DEFAULT_FLOW);
  };

  return (
    <InterviewFlowContext.Provider value={{ flow, updateFlow, resetFlow }}>
      {children}
    </InterviewFlowContext.Provider>
  );
}

export function useInterviewFlow() {
  const ctx = useContext(InterviewFlowContext);
  if (!ctx) throw new Error('useInterviewFlow must be used inside InterviewFlowProvider');
  return ctx;
}
