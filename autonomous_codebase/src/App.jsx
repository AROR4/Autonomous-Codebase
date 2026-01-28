import React from 'react'
import { useState , useEffect} from 'react'
import axios from 'axios'
import { API_BASE } from './const';


function App() {
  const [githubUrl, setGithubUrl] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState("");
  const [jobId, setJobId] = useState("");
  const [status, setStatus] = useState("");
  
  const checkStatus = async (jobId) => {
  try {
    const response = await axios.get(`${API_BASE}/status/${jobId}`);
    setStatus(response.data.status);

    if (response.data.status === "COMPLETED" || response.data.status === "FAILED") {
      setIsLoading(false);
    }
  } catch (err) {
    setError(`Failed to fetch status ${err.message}`);
    setIsLoading(false);
  }
};

const isValidGithubUrl = /^https:\/\/github\.com\/.+\/.+$/.test(githubUrl);

  useEffect(() => {
  if (!jobId) return;

  const interval = setInterval(() => {
    checkStatus(jobId);
  }, 2000);

  return () => clearInterval(interval);
}, [jobId]);



  const handleClick = async () => {
  if (!isValidGithubUrl) {
    setError("Please enter a valid GitHub repository URL");
    return;
  }

  setError("");
  setIsLoading(true);

  try {
    const response = await axios.post(`${API_BASE}/document`, {
      github_url: githubUrl,
    });

    setJobId(response.data.job_id);
    setStatus("PENDING");
  } catch (err) {
    setError(`Failed to submit job ${err.message}`);
    setIsLoading(false);
  }
};


  return (
    <div>
      <h1>Autonomous Codebase Documenter</h1>

      <input
        type="text"
        placeholder="Paste GitHub repo URL"
        value={githubUrl}
        onChange={(e) => setGithubUrl(e.target.value)}
      />

      <button
        onClick={handleClick}
        disabled={isLoading || !githubUrl || !isValidGithubUrl}
      >
        {isLoading ? "Processing..." : "Generate Documentation"}
      </button>

      {error && <p style={{ color: "red" }}>{error}</p>}

      {jobId && (
        <p>
          Job ID: {jobId} <br />
          Status: {status}
        </p>
      )}
    </div>
  )
}

export default App
