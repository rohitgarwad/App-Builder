import { useState, useEffect, useCallback } from 'react'
import './index.css'

interface Template {
  name: string
  display_name: string
  description: string
  techstack: string
}

interface BuildProgress {
  job_id: string
  status: string
  message: string
  progress_percent: number
  current_file?: string
  files_completed: number
  files_total: number
}

interface FileInfo {
  path: string
  purpose: string
}

interface BuildResult {
  job_id: string
  status: string
  project_name?: string
  description?: string
  techstack?: string
  files: FileInfo[]
  error?: string
  duration_seconds: number
}

const API_URL = 'http://localhost:8000'

function App() {
  const [prompt, setPrompt] = useState('')
  const [templates, setTemplates] = useState<Template[]>([])
  const [selectedTemplate, setSelectedTemplate] = useState<string | null>(null)
  const [isBuilding, setIsBuilding] = useState(false)
  const [progress, setProgress] = useState<BuildProgress | null>(null)
  const [result, setResult] = useState<BuildResult | null>(null)
  const [selectedFile, setSelectedFile] = useState<string | null>(null)
  const [fileContent, setFileContent] = useState<string>('')
  const [jobId, setJobId] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [isLoadingTemplates, setIsLoadingTemplates] = useState(true)
  const [isLoadingFile, setIsLoadingFile] = useState(false)
  const [showSuccess, setShowSuccess] = useState(false)

  // Fetch templates on mount
  useEffect(() => {
    setIsLoadingTemplates(true)
    fetch(`${API_URL}/api/templates`)
      .then(res => {
        if (!res.ok) throw new Error('Failed to load templates')
        return res.json()
      })
      .then(data => {
        setTemplates(data)
        setIsLoadingTemplates(false)
      })
      .catch(err => {
        console.error('Failed to load templates:', err)
        setIsLoadingTemplates(false)
      })
  }, [])

  // WebSocket connection for progress
  const connectWebSocket = useCallback((id: string) => {
    const ws = new WebSocket(`ws://localhost:8000/ws/${id}`)

    ws.onopen = () => {
      console.log('WebSocket connected')
    }

    ws.onmessage = (event) => {
      const data = JSON.parse(event.data) as BuildProgress
      setProgress(data)

      if (data.status === 'completed') {
        setIsBuilding(false)
        setShowSuccess(true)
        setTimeout(() => setShowSuccess(false), 3000)

        // Fetch final result
        fetch(`${API_URL}/api/status/${id}`)
          .then(res => res.json())
          .then((res: BuildResult) => {
            setResult(res)
          })
      } else if (data.status === 'failed') {
        setIsBuilding(false)
        setError(data.message)
      }
    }

    ws.onerror = () => {
      setError('WebSocket connection failed. Is the backend running?')
      setIsBuilding(false)
    }

    ws.onclose = () => {
      console.log('WebSocket closed')
    }

    return ws
  }, [])

  // Start build
  const handleBuild = async () => {
    if (!prompt.trim() && !selectedTemplate) return

    setIsBuilding(true)
    setError(null)
    setResult(null)
    setProgress(null)
    setSelectedFile(null)
    setFileContent('')

    try {
      const response = await fetch(`${API_URL}/api/build`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          prompt: prompt.trim(),
          template: selectedTemplate,
        }),
      })

      if (!response.ok) {
        const errData = await response.json()
        throw new Error(errData.detail || 'Failed to start build')
      }

      const data = await response.json()
      setJobId(data.job_id)
      connectWebSocket(data.job_id)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to start build')
      setIsBuilding(false)
    }
  }

  // View file content
  const handleViewFile = async (path: string) => {
    if (!jobId) return
    setSelectedFile(path)
    setIsLoadingFile(true)

    try {
      const response = await fetch(`${API_URL}/api/file/${jobId}/${path}`)
      if (!response.ok) throw new Error('File not found')
      const data = await response.json()
      setFileContent(data.content)
    } catch (err) {
      setFileContent('// Failed to load file content')
    } finally {
      setIsLoadingFile(false)
    }
  }

  // Copy to clipboard
  const handleCopy = async () => {
    if (fileContent) {
      await navigator.clipboard.writeText(fileContent)
    }
  }

  // Download project
  const handleDownload = () => {
    if (!jobId) return
    window.location.href = `${API_URL}/api/download/${jobId}`
  }

  // Reset form
  const handleReset = () => {
    setPrompt('')
    setSelectedTemplate(null)
    setProgress(null)
    setResult(null)
    setSelectedFile(null)
    setFileContent('')
    setJobId(null)
    setError(null)
  }

  return (
    <div className="app">
      <header className="header">
        <h1>🧠 App-Builder</h1>
        <div className="status">
          <span className={`status-dot ${isBuilding ? 'building' : ''}`}></span>
          <span>{isBuilding ? 'Building...' : 'Ready'}</span>
        </div>
      </header>

      <main className="main">
        {/* Success Toast */}
        {showSuccess && (
          <div className="toast success">
            ✅ Project generated successfully!
          </div>
        )}

        {/* Prompt Input */}
        <div className="card">
          <h2>🚀 Build Your Project</h2>
          <div className="prompt-form">
            <textarea
              className="prompt-textarea"
              placeholder="Describe your project in detail...&#10;&#10;Example: Create a modern todo app with React, featuring dark mode, local storage persistence, and smooth animations."
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              disabled={isBuilding}
            />

            {/* Templates */}
            <div>
              <h3 className="section-label">Or choose a template:</h3>
              <div className="templates">
                {isLoadingTemplates ? (
                  // Loading skeleton
                  <>
                    {[1, 2, 3, 4, 5].map(i => (
                      <div key={i} className="template-card skeleton">
                        <div className="skeleton-line" style={{ width: '60%' }}></div>
                        <div className="skeleton-line" style={{ width: '100%' }}></div>
                      </div>
                    ))}
                  </>
                ) : (
                  templates.map((t) => (
                    <div
                      key={t.name}
                      className={`template-card ${selectedTemplate === t.name ? 'selected' : ''}`}
                      onClick={() => !isBuilding && setSelectedTemplate(selectedTemplate === t.name ? null : t.name)}
                    >
                      <h3>{t.display_name}</h3>
                      <p>{t.description}</p>
                      <span className="template-tech">{t.techstack}</span>
                    </div>
                  ))
                )}
              </div>
            </div>

            <div className="button-group">
              <button
                className="btn btn-primary"
                onClick={handleBuild}
                disabled={isBuilding || (!prompt.trim() && !selectedTemplate)}
              >
                {isBuilding ? (
                  <>
                    <span className="loader"></span>
                    Building...
                  </>
                ) : (
                  '✨ Generate Project'
                )}
              </button>

              {(result || error) && (
                <button className="btn btn-secondary" onClick={handleReset}>
                  🔄 Start New
                </button>
              )}
            </div>
          </div>

          {/* Error */}
          {error && (
            <div className="alert error">
              <span className="alert-icon">❌</span>
              <div>
                <strong>Build Failed</strong>
                <p>{error}</p>
              </div>
            </div>
          )}

          {/* Progress */}
          {progress && isBuilding && (
            <div className="progress-container">
              <div className="progress-header">
                <span>{progress.message}</span>
                <span className="progress-percent">{progress.progress_percent}%</span>
              </div>
              <div className="progress-bar">
                <div
                  className="progress-fill"
                  style={{ width: `${progress.progress_percent}%` }}
                ></div>
              </div>
              {progress.current_file && (
                <div className="progress-status">
                  <span className="file-current">→ {progress.current_file}</span>
                  <span className="file-counter">
                    {progress.files_completed}/{progress.files_total} files
                  </span>
                </div>
              )}
            </div>
          )}
        </div>

        {/* Result */}
        {result && result.files.length > 0 && (
          <div className="card result-card">
            <div className="result-header">
              <div>
                <h2>📁 {result.project_name || 'Generated Project'}</h2>
                {result.description && <p className="result-desc">{result.description}</p>}
              </div>
              <div className="result-meta">
                <span className="badge">{result.techstack}</span>
                <span className="duration">{result.duration_seconds.toFixed(1)}s</span>
              </div>
            </div>

            <div className="files-grid">
              <div className="files-sidebar">
                <h3>Files ({result.files.length})</h3>
                <ul className="files-list">
                  {result.files.map((f) => (
                    <li
                      key={f.path}
                      className={`file-item ${selectedFile === f.path ? 'active' : ''}`}
                      onClick={() => handleViewFile(f.path)}
                    >
                      <span className="file-icon">
                        {f.path.endsWith('.tsx') || f.path.endsWith('.jsx') ? '⚛️' :
                          f.path.endsWith('.ts') || f.path.endsWith('.js') ? '📜' :
                            f.path.endsWith('.css') ? '🎨' :
                              f.path.endsWith('.html') ? '🌐' :
                                f.path.endsWith('.md') ? '📝' :
                                  f.path.endsWith('.json') ? '📋' : '📄'}
                      </span>
                      <div className="file-info">
                        <span className="file-name">{f.path}</span>
                        <span className="file-purpose">{f.purpose}</span>
                      </div>
                    </li>
                  ))}
                </ul>
              </div>

              <div className="code-preview">
                {selectedFile ? (
                  <>
                    <div className="code-preview-header">
                      <span>{selectedFile}</span>
                      <button className="btn-icon" onClick={handleCopy} title="Copy">
                        📋
                      </button>
                    </div>
                    {isLoadingFile ? (
                      <div className="code-loading">
                        <span className="loader"></span>
                        Loading...
                      </div>
                    ) : (
                      <pre><code>{fileContent}</code></pre>
                    )}
                  </>
                ) : (
                  <div className="code-placeholder">
                    <p>👈 Select a file to preview</p>
                  </div>
                )}
              </div>
            </div>

            <div className="download-section">
              <button className="btn btn-primary" onClick={handleDownload}>
                📥 Download as ZIP
              </button>
            </div>
          </div>
        )}
      </main>

      <footer className="footer">
        <p>Built with ❤️ using LangGraph, FastAPI, and React</p>
      </footer>
    </div>
  )
}

export default App
