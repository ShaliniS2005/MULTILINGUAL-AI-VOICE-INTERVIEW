
import { useEffect, useState } from "react";

const API_URL = "http://127.0.0.1:8001";

const JOB_ROLES = [
  "Software Developer",
  "Java Developer",
  "Python Developer",
  "Full Stack Developer",
  "Frontend Developer",
  "Backend Developer",
  "React Developer",
  "Web Developer",
  "Mobile App Developer",
  "Flutter Developer",
  "Android Developer",
  "AI Engineer",
  "Machine Learning Engineer",
  "Data Analyst",
  "Data Scientist",
  "Cloud Engineer",
  "DevOps Engineer",
  "Cybersecurity Analyst",
  "Network Engineer",
  "Software Tester",
  "QA Engineer",
  "Automation Tester",
  "UI/UX Designer",
  "Business Analyst",
  "HR Executive",
  "Digital Marketing Executive",
  "Mechanical Engineer",
  "Civil Engineer",
  "Electrical Engineer",
  "Electronics Engineer",
];

function InterviewScreen({ onBack }) {
  const [resumes, setResumes] = useState([]);
  const [resumeId, setResumeId] = useState("");
  const [interviewType, setInterviewType] = useState("Technical");
  const [language, setLanguage] = useState("English");
  const [jobRole, setJobRole] = useState("Software Developer");

  const [interviewId, setInterviewId] = useState("");
  const [questions, setQuestions] = useState([]);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [answers, setAnswers] = useState({});

  const [loadingResumes, setLoadingResumes] = useState(true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [started, setStarted] = useState(false);

  const token = sessionStorage.getItem("access_token");

  // Load the logged-in user's uploaded resumes
  useEffect(() => {
    async function fetchResumes() {
      if (!token) {
        setError("Please log in again. Your access token is missing.");
        setLoadingResumes(false);
        return;
      }

      try {
        const response = await fetch(`${API_URL}/api/resumes/`, {
          headers: {
            Authorization: `Bearer ${token}`,
            Accept: "application/json",
          },
        });

        const data = await response.json();

        if (!response.ok) {
          throw new Error(data.detail || "Unable to load resumes.");
        }

        const resumeList = Array.isArray(data)
          ? data
          : data.resumes || data.data || [];

        setResumes(resumeList);

        if (resumeList.length > 0) {
          setResumeId(resumeList[0].resume_id);
        } else {
          setError("No uploaded resumes found. Please upload your resume first.");
        }
      } catch (err) {
        setError(err.message || "Unable to load your resumes.");
      } finally {
        setLoadingResumes(false);
      }
    }

    fetchResumes();
  }, [token]);

  async function startInterview(event) {
    event.preventDefault();
    setError("");

    if (!token) {
      setError("Please log in again. Access token is missing.");
      return;
    }

    if (!resumeId) {
      setError("Please select an uploaded resume.");
      return;
    }

    try {
      setLoading(true);

      // STEP 1: Create interview
      const createResponse = await fetch(
        `${API_URL}/api/interviews/create`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${token}`,
          },
          body: JSON.stringify({
            resume_id: resumeId,
            interview_type: interviewType,
            language: language,
            job_role: jobRole,
          }),
        }
      );

      const createData = await createResponse.json();

      if (!createResponse.ok) {
        throw new Error(
          createData.detail || "Unable to create interview."
        );
      }

      const newInterviewId = createData.interview_id;

      if (!newInterviewId) {
        throw new Error("Interview ID was not returned by the server.");
      }

      setInterviewId(newInterviewId);

      // STEP 2: Generate exactly 20 AI questions
      const questionResponse = await fetch(
        `${API_URL}/api/interviews/${newInterviewId}/generate-questions`,
        {
          method: "POST",
          headers: {
            Authorization: `Bearer ${token}`,
            Accept: "application/json",
          },
        }
      );

      const questionData = await questionResponse.json();

      if (!questionResponse.ok) {
        throw new Error(
          questionData.detail || "Unable to generate AI questions."
        );
      }

      if (
        !Array.isArray(questionData.questions) ||
        questionData.questions.length !== 20
      ) {
        throw new Error(
          "The server did not return exactly 20 questions. Please try again."
        );
      }

      setQuestions(questionData.questions);
      setCurrentIndex(0);
      setAnswers({});
      setStarted(true);
    } catch (err) {
      setError(err.message || "Something went wrong.");
    } finally {
      setLoading(false);
    }
  }

  function updateAnswer(value) {
    setAnswers((previous) => ({
      ...previous,
      [currentIndex]: value,
    }));
  }

  function nextQuestion() {
    if (currentIndex < questions.length - 1) {
      setCurrentIndex((previous) => previous + 1);
    }
  }

  function previousQuestion() {
    if (currentIndex > 0) {
      setCurrentIndex((previous) => previous - 1);
    }
  }

  const currentQuestion = questions[currentIndex];

  return (
    <div className="interview-page">
      <div className="interview-container">

        <button
          type="button"
          className="back-button"
          onClick={onBack}
        >
          ← Back to Dashboard
        </button>

        {!started ? (
          <>
            <div className="interview-heading">
              <h1>Multilingual AI Voice Interview</h1>
              <p>
                Select your resume, job role, interview type and language
                to generate your personalized interview.
              </p>
            </div>

            <form
              onSubmit={startInterview}
              className="interview-form"
            >
              <label>Select Your Resume</label>

              {loadingResumes ? (
                <p>Loading your uploaded resumes...</p>
              ) : resumes.length > 0 ? (
                <select
                  value={resumeId}
                  onChange={(event) => setResumeId(event.target.value)}
                  required
                >
                  {resumes.map((resume) => (
                    <option
                      key={resume.resume_id}
                      value={resume.resume_id}
                    >
                      {resume.filename}
                    </option>
                  ))}
                </select>
              ) : (
                <p className="interview-error">
                  No resumes available. Upload a resume before starting.
                </p>
              )}

              <label>Select Job Role</label>

              <select
                value={jobRole}
                onChange={(event) => setJobRole(event.target.value)}
                required
              >
                {JOB_ROLES.map((role) => (
                  <option key={role} value={role}>
                    {role}
                  </option>
                ))}
              </select>

              <label>Interview Type</label>

              <select
                value={interviewType}
                onChange={(event) =>
                  setInterviewType(event.target.value)
                }
              >
                <option value="Technical">Technical Interview</option>
                <option value="HR">HR Interview</option>
              </select>

              <label>Interview Language</label>

              <select
                value={language}
                onChange={(event) =>
                  setLanguage(event.target.value)
                }
              >
                <option value="English">English</option>
                <option value="Tamil">Tamil</option>
                <option value="Hindi">Hindi</option>
                <option value="Malayalam">Malayalam</option>
                <option value="Kannada">Kannada</option>
                <option value="Telugu">Telugu</option>
              </select>

              <p className="interview-note">
                Your interview will contain exactly 20 AI-generated questions.
              </p>

              {error && (
                <p className="interview-error">{error}</p>
              )}

              <button
                type="submit"
                className="start-interview-button"
                disabled={
                  loading ||
                  loadingResumes ||
                  resumes.length === 0
                }
              >
                {loading
                  ? "Generating 20 AI Questions..."
                  : "Start Interview"}
              </button>
            </form>
          </>
        ) : (
          <>
            <div className="interview-heading">
              <h1>Your Interview</h1>
              <p>
                {jobRole} · {interviewType} Interview · {language}
              </p>
            </div>

            <div className="question-progress">
              Question {currentIndex + 1} of {questions.length}
            </div>

            <div className="question-card">
              <span className="question-category">
                {currentQuestion?.category || "Interview Question"} ·{" "}
                {currentQuestion?.difficulty || "General"}
              </span>

              <h2>{currentQuestion?.question}</h2>

              <label>Your Answer</label>

              <textarea
                rows="7"
                placeholder="Type your answer here..."
                value={answers[currentIndex] || ""}
                onChange={(event) =>
                  updateAnswer(event.target.value)
                }
              />

              <div className="question-navigation">
                <button
                  type="button"
                  onClick={previousQuestion}
                  disabled={currentIndex === 0}
                >
                  Previous
                </button>

                {currentIndex < questions.length - 1 ? (
                  <button
                    type="button"
                    onClick={nextQuestion}
                  >
                    Next Question →
                  </button>
                ) : (
                  <button
                    type="button"
                    onClick={() =>
                      setError(
                        "You have completed all 20 questions. Answer submission and AI evaluation are the next development step."
                      )
                    }
                  >
                    Finish Interview
                  </button>
                )}
              </div>

              {error && (
                <p className="interview-error">{error}</p>
              )}
            </div>

            <p className="interview-note">
              Interview ID: {interviewId}
            </p>
          </>
        )}
      </div>
    </div>
  );
}

export default InterviewScreen;
